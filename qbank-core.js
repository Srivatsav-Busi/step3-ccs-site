(function (root) {
  'use strict';
  function filterQuestions(questions, filters = {}, progress = {}) {
    const words = (filters.search || '').toLowerCase().trim().split(/\s+/).filter(Boolean);
    return questions.filter(q => {
      const p = progress[q.id] || {};
      if (filters.availability && filters.availability !== 'all' && q.status !== filters.availability) return false;
      if (filters.subject && q.subject !== filters.subject) return false;
      if (filters.block && q.block !== Number(filters.block)) return false;
      if (filters.practice === 'new' && typeof p.correct === 'boolean') return false;
      if (filters.practice === 'answered' && typeof p.correct !== 'boolean') return false;
      if (filters.practice === 'incorrect' && p.correct !== false) return false;
      if (filters.practice === 'bookmarked' && !p.bookmarked) return false;
      const haystack = [q.questionId, q.block, q.subject, q.topic, q.question, q.context,
        ...q.choices.map(c => c.text), q.explanation].join(' ').toLowerCase();
      return words.every(word => haystack.includes(word));
    });
  }
  function gradeAnswer(question, key) {
    if (question.status !== 'ready' || !question.answer || !question.choices.some(c => c.key === key)) return null;
    return key === question.answer;
  }
  function readProgress(raw, questions) {
    try {
      const data = JSON.parse(raw);
      if (!data || typeof data !== 'object' || Array.isArray(data)) return {};
      const known = questions ? new Map(questions.map(q => [q.id,q])) : null;
      const result = {};
      for (const [id, value] of Object.entries(data)) {
        if (!value || typeof value !== 'object' || (known && !known.has(id))) continue;
        const q = known && known.get(id);
        if (value.selected && (!/^[A-P]$/.test(value.selected) || (q && !q.choices.some(c => c.key === value.selected)))) continue;
        const entry = {bookmarked:value.bookmarked === true};
        if (value.selected && q && q.status === 'ready') {
          entry.selected = value.selected;
          entry.correct = gradeAnswer(q,value.selected);
        }
        if (value.revealed === true) entry.revealed = true;
        result[id] = entry;
      }
      return result;
    } catch (_) { return {}; }
  }
  function progressStats(progress) {
    const entries = Object.values(progress);
    const scored = entries.filter(p => typeof p.correct === 'boolean');
    const correct = scored.filter(p => p.correct).length;
    const bookmarked = entries.filter(p => p.bookmarked === true).length;
    return {answered:scored.length, correct, bookmarked, accuracy:scored.length ? Math.round(correct/scored.length*100) : 0};
  }
  function formatProseBlocks(rawText) {
    if (!rawText) return [];
    const cleaned = rawText
      .replace(/\n?(?:Time\s+Spent\s*:[^\n]*|Copyright\s*©[^\n]*|Last\s+updated\s*:[^\n]*)/gi, '')
      .trim();
    if (!cleaned) return [];
    const lines = cleaned.split('\n').map(l => l.trim()).filter(Boolean);
    const blocks = [];
    let current = '';
    const flush = (kind = 'p') => {
      if (current) { blocks.push({kind, text: current}); current = ''; }
    };
    let inObjective = false;
    let inExhibit = false;
    for (const line of lines) {
      if (/^\[Exhibit\s*[—:-]/i.test(line)) {
        flush(inObjective ? 'objective' : inExhibit ? 'exhibit' : 'p');
        inObjective = false;
        inExhibit = !line.endsWith(']');
        const cleanedLine = line.replace(/^\[/, '').replace(/\]$/, '');
        if (inExhibit) { current = cleanedLine; }
        else { blocks.push({kind: 'exhibit', text: cleanedLine}); }
        continue;
      }
      if (inExhibit) {
        const closing = line.endsWith(']');
        const cleanedLine = closing ? line.slice(0, -1) : line;
        current = current ? (current + '\n' + cleanedLine) : cleanedLine;
        if (closing) {
          flush('exhibit');
          inExhibit = false;
        }
        continue;
      }
      if (/^Educational\s+objective\s*:/i.test(line)) {
        flush(inObjective ? 'objective' : 'p');
        inObjective = true;
        const rest = line.replace(/^Educational\s+objective\s*:\s*/i, '').trim();
        if (rest) current = rest;
        continue;
      }
      const isChoiceNote = /^\(Choices?\s+[A-P]\b/i.test(line);
      const isBullet = /^[•\-–—*]\s+/.test(line) || /^\d+[.)]\s+/.test(line);
      const isMeta = /^(?:The following vignette|Item\s+\d+\s+of\s+\d+|Title\s*:|Hypothesis\s*:|Methods\s*:|Results\s*:|Conclusions?\s*:)/i.test(line);
      const isLabLine = /^[A-Za-z][A-Za-z0-9\s/()-]{0,28}\s+\d/.test(line) && line.length < 48;
      if (isChoiceNote || isBullet || isMeta || isLabLine) {
        flush(inObjective ? 'objective' : 'p');
        if (isChoiceNote) { inObjective = false; current = line; }
        else if (isBullet) { blocks.push({kind: 'bullet', text: line.replace(/^[•\-–—*]\s+/, '')}); }
        else if (isMeta) { blocks.push({kind: 'meta', text: line}); }
        else { blocks.push({kind: 'lab', text: line}); }
        continue;
      }
      if (!current) {
        current = line;
      } else {
        const endsSentence = /[.?!:]$/.test(current);
        const startsNewPara = endsSentence && current.length > 260 && /^[A-Z]/.test(line);
        if (startsNewPara) {
          flush(inObjective ? 'objective' : 'p');
          current = line;
        } else if (current.endsWith('-') && /^[a-z]/.test(line)) {
          current = current.slice(0, -1) + line;
        } else {
          current += ' ' + line;
        }
      }
    }
    flush(inObjective ? 'objective' : 'p');
    return blocks;
  }
  const api = {filterQuestions, gradeAnswer, readProgress, progressStats, formatProseBlocks};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.QbankCore = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
