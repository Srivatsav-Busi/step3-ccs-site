/* Text-only question practice; all content is rendered as text, never HTML. */
(() => {
  'use strict';
  const core = window.QbankCore;
  const $ = id => document.getElementById(id);
  const STORAGE_KEY = 'ccs-qbank-progress-v1';
  let questions = [], filtered = [], progress = {}, position = 0, selected = null, revealed = false;
  let filters = {}, struck = new Set();
  const element = (tag, className, text) => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const button = (text, className, callback) => {
    const node = element('button', className, text);
    node.type = 'button'; node.addEventListener('click', callback);
    return node;
  };
  function renderFormattedProse(text, className) {
    const container = element('div', `prose ${className || ''}`.trim());
    const blocks = core.formatProseBlocks ? core.formatProseBlocks(text) : [{kind:'p', text}];
    let bulletList = null;
    const closeList = () => { if (bulletList) { container.append(bulletList); bulletList = null; } };
    for (const block of blocks) {
      if (block.kind === 'bullet') {
        if (!bulletList) bulletList = element('ul', 'prose-list');
        bulletList.append(element('li', '', block.text));
        continue;
      }
      closeList();
      if (block.kind === 'objective') {
        const box = element('div', 'objective-box');
        box.append(element('strong', 'objective-label', 'Educational objective'), element('p', '', block.text));
        container.append(box);
      } else if (block.kind === 'exhibit') {
        const box = element('div', 'exhibit-box');
        const m = block.text.match(/^Exhibit\s*[—:-]\s*([^:]+):\s*([\s\S]*)$/i);
        if (m) {
          box.append(element('strong', 'exhibit-label', `Exhibit · ${m[1].trim()}`), element('div', 'exhibit-body', m[2].trim()));
        } else {
          box.append(element('strong', 'exhibit-label', 'Transcribed Exhibit'), element('div', 'exhibit-body', block.text));
        }
        container.append(box);
      } else if (block.kind === 'meta') {
        container.append(element('p', 'prose-meta', block.text));
      } else if (block.kind === 'lab') {
        container.append(element('p', 'prose-lab', block.text));
      } else {
        const choiceMatch = block.text.match(/^(\(Choices?\s+[A-P][^)]*\))\s*(.*)$/i);
        if (choiceMatch) {
          const p = element('p', 'prose-choice-note');
          p.append(element('strong', '', choiceMatch[1] + ' '), document.createTextNode(choiceMatch[2]));
          container.append(p);
        } else {
          container.append(element('p', '', block.text));
        }
      }
    }
    closeList();
    return container;
  }
  function save() {
    try { localStorage.setItem(STORAGE_KEY, JSON.stringify(progress)); }
    catch (_) { $('storage-note').textContent = 'Browser storage is unavailable. Progress lasts for this visit only.'; }
    renderStats();
  }
  function renderStats() {
    const stats = core.progressStats(progress);
    const setAnswered = filtered.filter(q => typeof progress[q.id]?.correct === 'boolean').length;
    $('stats').replaceChildren(
      element('div', '', `${filtered.length.toLocaleString()} questions in this set (${setAnswered.toLocaleString()} done)`),
      element('strong', '', `${stats.answered.toLocaleString()} answered · ${stats.accuracy}% correct`),
      element('div', '', `${stats.bookmarked.toLocaleString()} bookmarked`)
    );
    const resetBtn = $('reset-progress');
    if (resetBtn) resetBtn.disabled = Object.keys(progress).length === 0;
  }
  function updateFilters() {
    filters = Object.fromEntries(['search','subject','block','availability','practice'].map(id => [id,$(id).value]));
    filtered = core.filterQuestions(questions,filters,progress);
    position = 0;
    updateNavigation();
    renderQuestion();
    renderStats();
  }
  function updateNavigation() {
    const select = $('jump');
    select.replaceChildren();
    filtered.forEach((q,i) => {
      const p = progress[q.id];
      const mark = p?.correct === true ? ' ✓' : p?.correct === false ? ' ✗' : '';
      const star = p?.bookmarked ? ' ★' : '';
      const option = element('option','',`${i+1} / ${filtered.length} — Block ${q.block}, Q${q.questionId || '?'}${mark}${star}`);
      option.value = String(i); select.append(option);
    });
    select.value = String(position);
    $('question-nav').hidden = !filtered.length;
    $('previous').disabled = position === 0;
    $('next').disabled = position >= filtered.length - 1;
  }
  function move(index) {
    position = Math.min(Math.max(0,index),filtered.length-1);
    updateNavigation(); renderQuestion();
    $('question-host').scrollIntoView({block:'start',behavior:'instant'});
    const heading = $('question-title');
    if (heading) heading.focus({preventScroll:true});
  }
  function selectChoice(key) {
    if (revealed) return;
    const input = document.querySelector(`#choices input[value="${key}"]`);
    if (!input || input.disabled) return;
    input.checked = true;
    input.focus();
    input.dispatchEvent(new Event('change'));
  }
  function toggleStrike(key, label, strikeBtn) {
    if (revealed) return;
    if (struck.has(key)) struck.delete(key); else struck.add(key);
    const isStruck = struck.has(key);
    label.classList.toggle('struck', isStruck);
    strikeBtn.setAttribute('aria-pressed', String(isStruck));
    strikeBtn.title = isStruck ? `Restore choice ${key}` : `Cross out choice ${key}`;
  }
  function renderQuestion() {
    selected = null; revealed = false; struck = new Set();
    const host = $('question-host'); host.replaceChildren();
    const q = filtered[position];
    if (!q) {
      const empty = element('div','empty-state');
      empty.append(element('h2','','No questions match these filters'),element('p','','Try another subject, question set, or search term.'),button('Clear filters','action',clearFilters));
      host.append(empty); return;
    }
    const card = element('article','question-card');
    const heading = element('div','question-heading');
    const labels = element('div');
    const title = element('h2','',`${q.subject} · Block ${q.block}`);
    title.id = 'question-title'; title.tabIndex = -1;
    labels.append(title,element('p','question-meta',`Question ${q.questionId || 'ID unreadable'}${q.item ? ` · Item ${q.item}` : ''}`));
    const bookmark = button(progress[q.id]?.bookmarked ? 'Bookmarked' : 'Bookmark','action',() => {
      progress[q.id] = {...progress[q.id],bookmarked:!progress[q.id]?.bookmarked};
      bookmark.textContent = progress[q.id].bookmarked ? 'Bookmarked' : 'Bookmark';
      bookmark.setAttribute('aria-pressed',String(progress[q.id].bookmarked)); save(); updateNavigation();
    });
    bookmark.id = 'bookmark-btn';
    bookmark.setAttribute('aria-pressed',String(!!progress[q.id]?.bookmarked));
    heading.append(labels,bookmark); card.append(heading);
    if (q.issues.length) {
      const notice = element('div','notice','Source review needed. This item is not scored.');
      const list = element('ul'); q.issues.forEach(issue => list.append(element('li','',issue)));
      notice.append(list); card.append(notice);
    }
    if (q.context) {
      const context = element('details','context'); context.open = true;
      context.append(element('summary','','Shared case context'),renderFormattedProse(q.context)); card.append(context);
    }
    card.append(renderFormattedProse(q.question || 'The question text is missing from the supplied archive. Available explanation text is below.', 'question-text'));
    const choices = element('fieldset','choices'); choices.id = 'choices';
    choices.append(element('legend','','Select one answer (right-click or × to cross out)'));
    q.choices.forEach(choice => {
      const row = element('div', 'choice-row');
      const label = element('label','choice'); label.dataset.key = choice.key;
      const input = document.createElement('input'); input.type = 'radio'; input.name = 'answer'; input.value = choice.key;
      input.addEventListener('change',() => { selected = choice.key; $('check-answer').disabled = q.status !== 'ready'; });
      const textSpan = element('span','choice-text',`${choice.key}. ${choice.text}`);
      label.append(input, textSpan);
      const strikeBtn = button('×', 'strike-btn', e => { e.stopPropagation(); toggleStrike(choice.key, label, strikeBtn); });
      strikeBtn.setAttribute('aria-label', `Cross out choice ${choice.key}`);
      strikeBtn.setAttribute('aria-pressed', 'false');
      strikeBtn.title = `Cross out choice ${choice.key}`;
      label.addEventListener('contextmenu', e => { e.preventDefault(); toggleStrike(choice.key, label, strikeBtn); });
      row.append(label, strikeBtn);
      choices.append(row);
    });
    if (q.choices.length) card.append(choices);
    const actions = element('div','actions');
    const check = button('Check answer','action primary',() => reveal(true)); check.id = 'check-answer'; check.disabled = true;
    const show = button('Reveal answer','action',() => reveal(false)); show.id = 'reveal-answer';
    actions.append(check,show); card.append(actions);
    const answer = element('section','answer-panel'); answer.id = 'answer-panel'; answer.hidden = true; answer.setAttribute('aria-live','polite'); card.append(answer);
    const previous = progress[q.id];
    if (typeof previous?.correct === 'boolean') {
      const statusText = previous.correct ? 'Previously answered correctly. Choose again to retry.' : 'Previously answered incorrectly. Choose again to retry.';
      card.append(element('p','source-note',statusText));
    }
    host.append(card);
  }
  function reveal(score) {
    if (revealed) return;
    const q = filtered[position];
    if (score && (!selected || q.status !== 'ready')) return;
    revealed = true;
    const result = score ? core.gradeAnswer(q, selected) : null;
    progress[q.id] = {...progress[q.id],revealed:true};
    if (typeof result === 'boolean') Object.assign(progress[q.id],{selected,correct:result});
    save();
    updateNavigation();
    document.querySelectorAll('#choices input').forEach(input => {
      input.disabled = true;
      const label = input.closest('.choice');
      if (input.value === q.answer) { label.classList.add('correct'); label.append(element('span','choice-mark','✓ Correct')); }
      else if (score && input.value === selected) { label.classList.add('incorrect'); label.append(element('span','choice-mark','✗ Your answer')); }
    });
    document.querySelectorAll('#choices .strike-btn').forEach(btn => { btn.disabled = true; });
    $('check-answer').disabled = true; $('reveal-answer').disabled = true;
    const panel = $('answer-panel'); panel.hidden = false;
    panel.append(element('p',`verdict ${score ? (result ? 'is-correct' : 'is-incorrect') : ''}`.trim(),score ? (result ? 'Correct' : 'Incorrect') : 'Answer revealed · not scored'));
    const answerChoice = q.choices.find(c => c.key === q.answer);
    panel.append(element('p','answer-key',answerChoice ? `Answer: ${q.answer}. ${answerChoice.text}` : 'The correct answer could not be confirmed from the source.'));
    if (q.topic) panel.append(element('h3','',q.topic));
    else panel.append(element('h3','','Explanation'));
    panel.append(renderFormattedProse(q.explanation || 'No explanation was available in the archive.'));
    if (Array.isArray(q.notes) && q.notes.length) {
      panel.append(element('p', 'curation-note', `Source note: ${q.notes.join(' · ')}`));
    }
    panel.append(element('p','source-note',`Archive question ${q.questionId || '(ID unreadable)'} · Block ${q.block} · ${q.sources.length} source pages transcribed`));
    const actions = element('div','actions');
    actions.append(button('Try again','action',renderQuestion));
    if (position < filtered.length-1) actions.append(button('Next question','action primary',() => move(position+1)));
    panel.append(actions);
  }
  function clearFilters() {
    $('search').value=''; $('subject').value=''; $('block').value='';
    $('availability').value='ready'; $('practice').value='all'; updateFilters();
  }
  $('previous').addEventListener('click',() => move(position-1));
  $('next').addEventListener('click',() => move(position+1));
  $('jump').addEventListener('change',e => move(Number(e.target.value)));
  ['subject','block','availability','practice'].forEach(id => $(id).addEventListener('change',updateFilters));
  let searchTimer;
  $('search').addEventListener('input',() => { clearTimeout(searchTimer); searchTimer = setTimeout(updateFilters,180); });
  $('clear-filters').addEventListener('click',clearFilters);
  $('shuffle').addEventListener('click',() => {
    filtered = core.filterQuestions(questions, filters, progress);
    for (let i=filtered.length-1; i>0; i--) { const j=Math.floor(Math.random()*(i+1)); [filtered[i],filtered[j]]=[filtered[j],filtered[i]]; }
    position=0; updateNavigation(); renderQuestion(); renderStats();
  });
  if ($('reset-progress')) {
    $('reset-progress').addEventListener('click', () => {
      if (!Object.keys(progress).length) return;
      if (!window.confirm('Clear all saved Qbank answers and bookmarks in this browser?')) return;
      progress = {};
      save();
      updateFilters();
    });
  }
  document.addEventListener('keydown', e => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const tag = (e.target && e.target.tagName || '').toLowerCase();
    if (tag === 'input' && e.target.type !== 'radio') return;
    if (tag === 'textarea' || tag === 'select') return;
    const q = filtered[position];
    if (!q) return;
    const key = e.key;
    if (key === 'ArrowLeft' && position > 0) { e.preventDefault(); move(position - 1); }
    else if (key === 'ArrowRight' && position < filtered.length - 1) { e.preventDefault(); move(position + 1); }
    else if (key === 'Enter' && tag !== 'button') {
      if (!revealed && selected && q.status === 'ready') { e.preventDefault(); reveal(true); }
      else if (revealed && position < filtered.length - 1) { e.preventDefault(); move(position + 1); }
    } else if (/^[a-p]$/i.test(key) && !revealed && q.choices.some(c => c.key === key.toUpperCase())) {
      e.preventDefault(); selectChoice(key.toUpperCase());
    } else if (/^[1-9]$/.test(key) && !revealed) {
      const choice = q.choices[Number(key) - 1];
      if (choice) { e.preventDefault(); selectChoice(choice.key); }
    } else if (key.toLowerCase() === 'm') {
      const bm = $('bookmark-btn');
      if (bm) { e.preventDefault(); bm.click(); }
    }
  });
  async function load() {
    try {
      const response = await fetch('qbank-data.json');
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();
      if (!Array.isArray(data.questions) || !data.questions.length) throw new Error('No imported questions');
      questions = data.questions;
      try { progress=core.readProgress(localStorage.getItem(STORAGE_KEY),questions); }
      catch (_) { $('storage-note').textContent='Browser storage is unavailable. Progress lasts for this visit only.'; }
      const subjectCounts = new Map();
      const blockCounts = new Map();
      questions.forEach(q => {
        subjectCounts.set(q.subject, (subjectCounts.get(q.subject) || 0) + 1);
        blockCounts.set(q.block, (blockCounts.get(q.block) || 0) + 1);
      });
      [...subjectCounts.keys()].sort().forEach(subject => {
        const option=element('option','',`${subject} (${subjectCounts.get(subject)})`);
        option.value=subject; $('subject').append(option);
      });
      [...blockCounts.keys()].sort((a,b)=>a-b).forEach(block => {
        const option=element('option','',`Block ${block} (${blockCounts.get(block)})`);
        option.value=String(block); $('block').append(option);
      });
      $('library-summary').textContent=`${data.stats.questions.toLocaleString()} extracted questions · About this collection`;
      $('library-details').textContent=`${data.stats.ready.toLocaleString()} questions available for practice; ${data.stats.review.toLocaleString()} need source review. All ${data.stats.sourceImages.toLocaleString()} source pages were processed. Empty archive blocks cannot be reconstructed.`;
      $('loading').hidden=true; $('study').hidden=false; updateFilters();
    } catch (error) {
      $('loading').replaceChildren(document.createTextNode('The question bank could not be loaded. Serve this folder through a local web server and try again. '),button('Retry','action',load));
    }
  }
  load();
})();
