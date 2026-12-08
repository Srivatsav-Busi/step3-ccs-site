"""Build a text-only Qbank from local OCR; no source images are published.

Generate OCR with scripts/ocr_qbank.swift first. All paths and extraction
decisions remain in qbank-import-report.json for repeatable auditing.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
import hashlib
import json
from pathlib import Path
import re

SUBJECTS = {
    'CARDIO': 'Cardiology', 'ENDO': 'Endocrinology', 'GI': 'Gastroenterology',
    'PULMONOLOGY': 'Pulmonology', 'RENAL': 'Renal', 'PSYCH': 'Psychiatry',
    'OBGYN': 'Obstetrics', 'FEMALE': 'Gynecology', 'MALE': 'Male reproductive',
    'RHEUMA': 'Rheumatology', 'NEURO-HEMA-ONCO': 'Neurology / Hematology',
    'NEURO': 'Neurology', 'HEMA-ONCO': 'Hematology / Oncology', 'ID': 'Infectious disease',
    'POISONING-INVIRONMENTAL': 'Toxicology / Environmental', 'ALLERY-IMMUNO': 'Allergy / Immunology',
    'ENT': 'ENT', 'OPHTHALMOLOGY': 'Ophthalmology', 'DERM': 'Dermatology',
    'MISCELLANEOUS': 'Miscellaneous', 'GENERAL PRINCIPLES': 'General principles',
    'ETHICS': 'Ethics', 'BIOSTATISTICS-EPIDEMIOLOGY': 'Biostatistics / Epidemiology',
}
CHOICE = re.compile(r'^\s*[vV/\\√•○●◯©®✓✔✗×Oo0\s]*([A-P])[.)]\s*(.+)')
VISUAL = re.compile(r'\b(?:shown (?:below|above|in the|on the|in this)|(?:image|photograph|radiograph|tracing|micrograph|electrocardiogram|ECG|EKG|x-ray|CT scan|MRI) (?:is |are )?shown|see (?:the )?(?:image|exhibit)|refer to (?:the )?(?:figure|image)|in (?:the |this )?(?:photograph|figure|image|exhibit)|accompanying (?:figure|image|graph|photograph|exhibit)|media exhibit|illustrated|pictured)\b', re.I)
HOMOGLYPHS = str.maketrans('АВСЕНКМОРТаеорсух', 'ABCEHKMOPTaeopcyx')
EXHIBIT_NOISE = re.compile(r'\s*(?:Media Exhibit|Exhibit Display\b.*|View Drug Ad)\s*$', re.I)
TAIL_RADIO_NOISE = re.compile(r"\s+(?:[•O]\s*['\"Iil]|•)\s*$")


def parse_header(text):
    qid = re.search(r'(?:[QOo0]\s*[.,]?\s*)?[I1l]d\s*[:.;]?\s*(\d{3,})', text, re.I)
    item = re.search(r'\b(?:[I1l]?t)?em\s*[:.;]?\s*(\d+)\s*o[ft]\s*\d+', text, re.I)
    return (qid.group(1) if qid else None, int(item.group(1)) if item else None)


def clean_text(text):
    text = text.translate(HOMOGLYPHS).replace('\u00a0', ' ')
    return re.sub(r'[ \t]+', ' ', text).strip()


PCT = re.compile(r'\s*[\[(]\s*\d+(?:\.\d+)?\s*%\s*[\])]')
EXPLANATION_BREAK = re.compile(r'^(?:Explanation\s*:|Educational\s+objective\s*:|\(Choices?\s+[A-P]\b|Time\s+Spent\s*:|Copyright\b|Last\s+updated\s*:|Media\s+Exhibit\b|Exhibit\s+Display\b)', re.I)


def parse_choices(text):
    text = re.split(r'\bExplanation\s*:', text, flags=re.I)[0]
    stem, choices = [], []
    choice_closed = False
    for line in text.splitlines():
        raw = clean_text(line)
        has_pct = bool(PCT.search(raw))
        line = TAIL_RADIO_NOISE.sub('', EXHIBIT_NOISE.sub('', PCT.sub('', raw))).strip(' |')
        if not line:
            continue
        if choices and EXPLANATION_BREAK.match(line):
            break
        match = CHOICE.match(line)
        if match and (choices or match.group(1) == 'A'):
            value = TAIL_RADIO_NOISE.sub('', EXHIBIT_NOISE.sub('', PCT.sub('', match.group(2)))).strip(' |')
            choices.append({'key': match.group(1), 'text': value})
            choice_closed = has_pct
        elif choices:
            if choice_closed:
                break
            if not re.match(r'^(?:Correct|Incorrect|Time spent|[0-9]+%|[0-9]+ sec|View Drug Ad)', line, re.I):
                choices[-1]['text'] += ' ' + line
                if has_pct:
                    choice_closed = True
        else:
            stem.append(line)
    return '\n'.join(stem), choices


def normalized(text):
    return re.sub(r'\W+', '', text).lower()


def merge_pages(pages):
    """Merge scrolling pages by matching a suffix to the next page's prefix."""
    result = []
    for page in pages:
        incoming = [clean_text(x) for x in page.splitlines() if clean_text(x)]
        if not incoming:
            continue
        # Fully repeated screens are common. Match normalized whole-page text.
        old = normalized('\n'.join(result))
        new = normalized('\n'.join(incoming))
        if new and new in old:
            continue
        if not result:
            result = incoming
            continue
        # Align whole lines so text recovered *inside* an overlapping region is
        # inserted at its original position rather than discarded with the prefix.
        old_lines = [normalized(line) for line in result]
        new_lines = [normalized(line) for line in incoming]
        for i, line in enumerate(new_lines):
            if line in old_lines or len(line) < 15:
                continue
            matches = [(SequenceMatcher(None,line,other,autojunk=False).ratio(),other)
                       for other in old_lines[-80:] if abs(len(line)-len(other)) < max(15,len(line)*.2)]
            score, match = max(matches,default=(0,''))
            if score >= .92:
                new_lines[i] = match
        merged = []
        for tag,a,b,c,d in SequenceMatcher(None,old_lines,new_lines,autojunk=False).get_opcodes():
            if tag == 'equal':
                for old_line,new_line in zip(result[a:b],incoming[c:d]):
                    merged.append(max((old_line,new_line),key=len))
            elif tag == 'delete':
                merged.extend(result[a:b])
            elif tag == 'insert':
                merged.extend(incoming[c:d])
            else:
                old_part, new_part = '\n'.join(result[a:b]), '\n'.join(incoming[c:d])
                if normalized(new_part) in normalized(old_part):
                    merged.extend(result[a:b])
                elif normalized(old_part) in normalized(new_part):
                    merged.extend(incoming[c:d])
                elif SequenceMatcher(None,normalized(old_part),normalized(new_part),autojunk=False).ratio() >= .75:
                    merged.extend(max((result[a:b],incoming[c:d]),key=lambda lines:len(' '.join(lines))))
                else:
                    merged.extend(result[a:b]); merged.extend(incoming[c:d])
        result = merged
    return '\n'.join(result)


def subject_for(source):
    folder = Path(source).parent.name
    match = re.match(r'BLOCK\d+-(.*?)-(?:QS|ANSW)', folder, re.I)
    name = match.group(1).upper() if match else 'Unknown'
    return SUBJECTS.get(name, name.title())


def _qids_compatible(q1, q2):
    if not q1 or not q2:
        return True
    if q1 == q2 or q1.startswith(q2) or q2.startswith(q1):
        return True
    if len(q1) == len(q2) and len(q1) >= 4 and sum(a != b for a, b in zip(q1, q2)) <= 1:
        return True
    return len(q1) >= 3 and len(q2) >= 3 and q1[:3] == q2[:3]


def infer_answer_from_explanation(choices, explanation):
    """Fallback when the green checkmark was scrolled off: if the explanation
    explicitly eliminates all choices except one via '(Choice X)' notes, return it."""
    keys = [c['key'] for c in choices]
    if len(keys) < 2 or not explanation:
        return None
    mentioned = set()
    for match in re.finditer(r'\(Choices?\s+([A-P](?:(?:\s*,\s*|\s*,?\s*and\s+|\s*&\s*)[A-P])*)\)', explanation):
        mentioned.update(re.findall(r'\b[A-P]\b', match.group(1)))
    remaining = [k for k in keys if k not in mentioned]
    return remaining[0] if len(remaining) == 1 else None


def is_non_question_page(record):
    """Identify browser popup screenshots (e.g., external FDA/NIH URLs) that are not Qbank screens."""
    if record.get('qid') or record.get('item'):
        return False
    _, choices = parse_choices(record.get('text', ''))
    if choices:
        return False
    return bool(re.search(r'(?:https?://|www\.|U\.S\. Food and Drug Administration|National Center for[\s\S]{0,40}Complementary)', record.get('text', ''), re.I))


def _pick_qid(pages):
    qids = [p['qid'] for p in pages if p.get('qid')]
    if not qids:
        return None
    counts = Counter(qids)
    # Prefer >=4-digit QIDs over 3-digit truncated ones, then highest frequency, then longest.
    return max(counts, key=lambda q: (len(q) >= 4, counts[q], len(q)))


def build_questions(records):
    groups = defaultdict(list)
    by_item_raw = defaultdict(list)
    no_item = []
    for record in records:
        if record.get('item') is not None:
            by_item_raw[(record['block'], record['item'])].append(record)
        else:
            no_item.append(record)
    for (block, item), recs in by_item_raw.items():
        qids = [r['qid'] for r in recs if r.get('qid')]
        if all(_qids_compatible(qids[0], q) for q in qids[1:]):
            groups[(block, ('item', item))].extend(recs)
        else:
            for r in recs:
                subkey = r['qid'] or ('unidentified-' + hashlib.sha256(r['source'].encode()).hexdigest()[:12])
                groups[(block, ('item-qid', item, subkey))].append(r)
    for record in no_item:
        qid = record.get('qid')
        if qid:
            # Attach to an existing (block, item) group only if unambiguous and compatible.
            matches = [k for k, v in groups.items() if k[0] == record['block'] and any(p.get('qid') == qid for p in v)]
            if len(matches) == 1:
                groups[matches[0]].append(record)
                continue
        subkey = qid or ('unidentified-' + hashlib.sha256(record['source'].encode()).hexdigest()[:12])
        groups[(record['block'], ('qid', subkey))].append(record)
    questions = []
    used_ids = set()
    for (block, gkey), pages in sorted(groups.items(), key=lambda v: (v[0][0], min((p.get('item') or 999) for p in v[1]), str(v[0][1]))):
        best_qid = _pick_qid(pages)
        qid_slug = best_qid or ('unidentified-' + hashlib.sha256(pages[0]['source'].encode()).hexdigest()[:12])
        qpages = [p for p in pages if p['role'] == 'question']
        apages = [p for p in pages if p['role'] == 'answer']
        # Answer pages often include the complete stem and can recover a missing question page.
        candidates = []
        for p in qpages + apages:
            stem, choices = parse_choices(p['text'])
            if choices:
                candidates.append((stem, choices, p))
        # A long stem may continue on the first explanation screenshot.
        answer_prefixes = []
        for p in apages:
            split = re.split(r'\bExplanation\s*:',p['text'],maxsplit=1,flags=re.I)
            answer_prefixes.append(split[0])
            if len(split) > 1:
                combined_stem, combined_choices = parse_choices(merge_pages(answer_prefixes))
                if combined_choices:
                    candidates.append((combined_stem,combined_choices,p))
                break
        def candidate_score(candidate):
            keys = [c['key'] for c in candidate[1]]
            return (keys == [chr(65+i) for i in range(len(keys))], len(keys), len(candidate[0]))
        best = max(candidates, key=candidate_score, default=None)
        if best:
            stem, choices, _ = best
            # Question continuation pages may carry extra choices or missing stem text.
            if len(qpages) > 1:
                joined_stem, joined_choices = parse_choices(merge_pages([p['text'] for p in qpages]))
                keys = [c['key'] for c in joined_choices]
                if keys == sorted(set(keys)) and len(keys) >= len(choices):
                    stem, choices = joined_stem, joined_choices
        else:
            stem, choices = parse_choices(merge_pages([p['text'] for p in qpages]))
        explanations, started = [], False
        has_explanation_label = any(re.search(r'\bExplanation\s*:',p['text'],re.I) for p in apages)
        for p in apages:
            split = re.split(r'\bExplanation\s*:', p['text'], maxsplit=1, flags=re.I)
            if len(split) > 1:
                explanations.append(split[1]); started = True
            elif started:
                explanations.append(p['text'])
            elif not has_explanation_label:
                _, page_choices = parse_choices(p['text'])
                if not page_choices:
                    explanations.append(p['text'])
        explanation = merge_pages(explanations)
        answers = sorted(set(a for p in apages for a in p['correct']))
        answer = answers[0] if len(answers) == 1 else None
        notes = []
        if not answer and choices and explanation:
            inferred = infer_answer_from_explanation(choices, explanation)
            if inferred:
                answer = inferred
                notes.append('Answer confirmed from explanation distractor elimination (checkmark not captured on screenshot)')
        issues = []
        if not best_qid:
            issues.append('Question ID could not be read')
        if not stem or len(stem) < 40:
            issues.append('Question text is missing or incomplete')
        keys = [c['key'] for c in choices]
        if len(keys) < 2 or keys != [chr(65+i) for i in range(len(keys))]:
            issues.append('Answer choices are missing or incomplete')
        if not answer or answer not in keys:
            issues.append('Correct answer could not be confirmed from the source')
        if not explanation:
            issues.append('Explanation is missing')
        elif not has_explanation_label:
            if len(explanation) >= 200 and answer:
                notes.append('Opening line of explanation scrolled above capture viewport')
            else:
                issues.append('Explanation start is missing from the source')
        visual = any(p.get('visual') for p in qpages) or bool(VISUAL.search(stem))
        if visual:
            issues.append('Question may require a figure, table, or exhibit that is not available as text')
        items = sorted(set(p['item'] for p in pages if p.get('item')))
        if len(items) > 1:
            issues.append('Conflicting source item numbers')
        topic = next((p.get('topic') for p in apages if p.get('topic')), '')
        item_num = items[0] if items else None
        q_uid = f'b{block}-q{qid_slug}'
        if q_uid in used_ids:
            q_uid = f'b{block}-i{item_num or 0}-q{qid_slug}'
        used_ids.add(q_uid)
        questions.append({
            'id': q_uid, 'questionId': best_qid, 'block': block,
            'item': item_num, 'subject': pages[0].get('subject', subject_for(pages[0]['source'])),
            'topic': topic, 'question': stem, 'choices': choices, 'answer': answer,
            'explanation': explanation, 'status': 'review' if issues else 'ready',
            'issues': issues, 'notes': notes, 'sources': [p['source'] for p in pages],
        })
    by_item = {(q['block'], q['item']): q for q in questions if q['item']}
    for q in questions:
        q['context'] = ''
        followup = re.search(r'Item\s+(\d+)\s+of\s+(\d+)',q['question'],re.I)
        if followup and int(followup.group(1)) > 1 and q['item']:
            step, total = map(int, followup.groups())
            earlier = [by_item.get((q['block'],q['item']-offset)) for offset in range(step-1,0,-1)]
            if all(earlier):
                q['context'] = '\n\n'.join(p['question'] for p in earlier)
            else:
                q['issues'].append('Shared case context is missing from the archive')
                q['status'] = 'review'
    return questions


def apply_curation(questions, curation):
    """Apply auditable curation overlays (visual exhibit transcriptions, reconstructed
    answers/explanations for archive-incomplete blocks, false-positive visual clears)."""
    if not curation:
        return questions
    visual_issue = 'Question may require a figure, table, or exhibit that is not available as text'
    for q in questions:
        entry = curation.get(q['id'])
        if not entry:
            continue
        notes = list(q.get('notes') or [])
        if entry.get('question'):
            q['question'] = entry['question']
        if entry.get('exhibitText'):
            q['question'] = (q['question'].rstrip() + '\n\n' + entry['exhibitText'].strip()).strip()
        if entry.get('choices'):
            q['choices'] = entry['choices']
        if entry.get('context'):
            q['context'] = entry['context']
        if entry.get('answer'):
            q['answer'] = entry['answer']
        if entry.get('explanation'):
            q['explanation'] = entry['explanation']
        if entry.get('topic'):
            q['topic'] = entry['topic']
        if entry.get('note'):
            notes.append(entry['note'])
        q['notes'] = notes
        # Re-evaluate issues cleanly after overlay.
        issues = []
        if not q['questionId']:
            issues.append('Question ID could not be read')
        if not q['question'] or len(q['question']) < 40:
            issues.append('Question text is missing or incomplete')
        keys = [c['key'] for c in q['choices']]
        if len(keys) < 2 or keys != [chr(65+i) for i in range(len(keys))]:
            issues.append('Answer choices are missing or incomplete')
        if not q['answer'] or q['answer'] not in keys:
            issues.append('Correct answer could not be confirmed from the source')
        if not q['explanation']:
            issues.append('Explanation is missing')
        if visual_issue in q['issues'] and not (entry.get('clearVisual') or entry.get('exhibitText')):
            issues.append(visual_issue)
        if 'Shared case context is missing from the archive' in q['issues'] and not entry.get('context') and not entry.get('clearMissingContext'):
            issues.append('Shared case context is missing from the archive')
        q['issues'] = issues
        q['status'] = 'review' if issues else 'ready'
    return questions


def read_page(path, root):
    from PIL import Image, ImageDraw
    import numpy as np
    page = json.loads(path.read_text())
    source = Path(page['source'])
    relative = str(source.relative_to(root))
    lines = page['lines']
    vision_header = '\n'.join(l['text'] for l in lines if l['x'] >= 90 and l['y'] < 50)
    qid, item = parse_header(vision_header)
    if page.get('headerText'):
        h_qid, h_item = parse_header(page['headerText'])
        if h_qid and (not qid or len(h_qid) > len(qid)):
            qid = h_qid
        if not item and h_item:
            item = h_item
    # Fixed capture viewport: exclude the question navigator and application toolbar.
    body = [l for l in lines if l['x'] >= 98 and l['y'] >= 53.5 and l['y'] + l['height'] <= 669 and l['x'] < 1248]
    right_choices = [l for l in body if l['x'] >= 600 and CHOICE.match(l['text'])]
    block_num = int(re.search(r'BLOCK(\d+)', source.parent.name, re.I).group(1))
    is_split_pane = len(right_choices) >= 2 or (
        block_num >= 47
        and not any(l['x'] < 595 and l['x'] + l['width'] > 635 for l in body)
        and len([l for l in body if l['x'] + l['width'] <= 635]) >= 10
        and len([l for l in body if l['x'] >= 620]) >= 10
    )
    if is_split_pane:
        left_col = sorted([l for l in body if l['x'] < 610], key=lambda l: (round(l['y']/6), l['x']))
        right_col = sorted([l for l in body if l['x'] >= 610], key=lambda l: (round(l['y']/6), l['x']))
        body = left_col + right_col
    else:
        body.sort(key=lambda l: (round(l['y']/6), l['x']))
    correct = []
    with Image.open(source) as im:
        pixels = np.array(im.convert('RGB'))
        for line in body:
            choice = CHOICE.match(line['text'])
            if not choice:
                continue
            x, y = int(line['x']), int(line['y'])
            w, h = int(line['width'])+2, int(line['height'])+2
            min_x = 600 if (is_split_pane and x >= 610) else 98
            crop = pixels[max(0,y-2):y+h+2, max(min_x,x-48):x+w].astype(int)
            green = (crop[:,:,1] > 95) & (crop[:,:,1] > crop[:,:,0]*1.5) & (crop[:,:,1] > crop[:,:,2]*1.4)
            if green.sum() >= 12:
                correct.append(choice.group(1))
        # Detect visual information not represented by OCR text. Mask recognized
        # text, then measure remaining ink in the content viewport. The blue
        # application chrome and answer-choice outlines are excluded.
        masked = im.convert('RGB')
        draw = ImageDraw.Draw(masked)
        explanation_y = next((l['y'] for l in body if re.match(r'Explanation\s*:',l['text'],re.I)),668)
        for line in lines:
            draw.rectangle((line['x']-4,line['y']-4,line['x']+line['width']+4,line['y']+line['height']+4),fill='white')
        remaining = np.array(masked)[58:int(explanation_y),110:1225].astype(int)
        ink = (remaining.min(axis=2)<160) & ~((remaining[:,:,2]>remaining[:,:,0]*1.3)&(remaining[:,:,2]>remaining[:,:,1]*1.1))
        has_graphic = int(ink.sum()) > 4500
    footer = [l['text'] for l in lines if 90 < l['x'] < 620 and 670 < l['y'] < 695]
    text = '\n'.join(l['text'] for l in body)
    return dict(source=relative, block=block_num,
        role='question' if '-QS' in source.parent.name.upper() else 'answer',
        subject=subject_for(source), qid=qid, item=item, text=text,
        correct=correct, visual=bool(VISUAL.search(text)) or has_graphic, topic=footer[0] if footer else '')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('source', type=Path)
    parser.add_argument('--cache', type=Path, default=Path('.qbank-cache/ocr'))
    parser.add_argument('--output', type=Path, default=Path('qbank-data.json'))
    parser.add_argument('--prepare', action='store_true', help='Create the local OCR manifest and exit')
    parser.add_argument('--from-records', action='store_true', help='Reuse .qbank-cache/records.json instead of re-reading PNGs')
    parser.add_argument('--curation', type=Path, default=Path('scripts/qbank_curation.json'))
    args = parser.parse_args()
    if args.prepare:
        files=sorted(str(p.resolve()) for p in args.source.rglob('*.png'))
        args.cache.parent.mkdir(parents=True, exist_ok=True)
        manifest=args.cache.parent/'manifest.json'
        manifest.write_text(json.dumps(files))
        print(f'{len(files)} image paths written to {manifest}')
        return
    records_path = args.cache.parent / 'records.json'
    if args.from_records and records_path.exists():
        records = json.loads(records_path.read_text())
        image_count = len(records)
    else:
        cache_paths = sorted(args.cache.glob('*.json'), key=lambda p: int(p.stem))
        with ThreadPoolExecutor(max_workers=8) as pool:
            records = list(pool.map(lambda p: read_page(p, args.source), cache_paths))
        records_path.write_text(json.dumps(records, ensure_ascii=False))
        image_count = len(list(args.source.rglob('*.png')))
        if len(records) != image_count:
            raise SystemExit(f'Incomplete OCR: {len(records)} records for {image_count} images')
    non_question_pages = [r for r in records if is_non_question_page(r)]
    question_records = [r for r in records if not is_non_question_page(r)]
    questions = build_questions(question_records)
    curation = json.loads(args.curation.read_text()) if args.curation.exists() else {}
    questions = apply_curation(questions, curation)
    report = {
        'sourceImages': image_count, 'processedImages': len(records),
        'nonQuestionImages': len(non_question_pages), 'questions': len(questions),
        'ready': sum(q['status']=='ready' for q in questions),
        'review': sum(q['status']=='review' for q in questions),
        'curated': sum(bool(q.get('notes')) for q in questions),
        'issues': dict(Counter(issue for q in questions for issue in q['issues'])),
        'blocks': [dict(block=b, questions=sum(q['block']==b for q in questions),
            questionImages=sum(r['block']==b and r['role']=='question' for r in question_records),
            answerImages=sum(r['block']==b and r['role']=='answer' for r in question_records)) for b in range(1,50)],
        'nonQuestionPages': [{'source': r['source'], 'block': r['block'], 'text': r['text'][:160]} for r in non_question_pages],
        'unidentifiedPages': [r for r in question_records if not r['qid']],
        'headerCorrections': json.loads(Path('.qbank-cache/header-audit.json').read_text()) if Path('.qbank-cache/header-audit.json').exists() else [],
        'reviewQuestions': [{'id':q['id'], 'issues':q['issues'], 'sources':q['sources']} for q in questions if q['issues']],
    }
    data = {'version':1, 'source':'Local Step 3 archive (2016 screenshots)',
        'notice':'Text extracted from the supplied archive. OCR may contain errors; curated exhibits and reconstructed explanations are labeled on their cards.',
        'stats':{k:report[k] for k in ['sourceImages','processedImages','nonQuestionImages','questions','ready','review','curated']}, 'questions':questions}
    args.output.write_text(json.dumps(data, ensure_ascii=False, separators=(',',':'))+'\n')
    Path('qbank-import-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ['blocks','reviewQuestions','unidentifiedPages','headerCorrections','nonQuestionPages']}, indent=2))


if __name__ == '__main__':
    main()
