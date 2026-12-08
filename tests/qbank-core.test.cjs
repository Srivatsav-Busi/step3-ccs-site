const test = require('node:test');
const assert = require('node:assert/strict');
const { filterQuestions, gradeAnswer, readProgress, progressStats, formatProseBlocks } = require('../qbank-core.js');

const questions = [
  {id:'one', status:'ready', subject:'Renal', block:13, question:'A patient has hematuria.', choices:[{key:'A',text:'Alpha'},{key:'B',text:'Beta'}],answer:'B',explanation:'Because beta'},
  {id:'two', status:'review', subject:'Renal', block:13, question:'See image.', choices:[],answer:null,explanation:''},
  {id:'three', status:'ready', subject:'Cardiology', block:1, question:'Chest pain.', choices:[{key:'A',text:'Alpha'}],answer:'A',explanation:''}
];

test('practice excludes incomplete records and combines subject and text filters', () => {
  assert.deepEqual(filterQuestions(questions, {availability:'ready',subject:'Renal',search:'HEMATURIA'}, {}).map(q=>q.id), ['one']);
  assert.deepEqual(filterQuestions(questions, {availability:'review'}, {}).map(q=>q.id), ['two']);
});
test('incorrect filter excludes revealed but ungraded questions', () => {
  const progress = {one:{selected:'A',correct:false},three:{revealed:true}};
  assert.deepEqual(filterQuestions(questions,{practice:'incorrect'},progress).map(q=>q.id),['one']);
});
test('grading never scores review questions or invalid choices', () => {
  assert.equal(gradeAnswer(questions[0],'B'),true);
  assert.equal(gradeAnswer(questions[0],'A'),false);
  assert.equal(gradeAnswer(questions[0],'Z'),null);
  assert.equal(gradeAnswer(questions[1],'A'),null);
});
test('corrupt progress cannot crash the app or forge answered records', () => {
  assert.deepEqual(readProgress('{bad'),{});
  assert.deepEqual(readProgress('null'),{});
  assert.deepEqual(readProgress('{"one":{"selected":"Z","correct":true},"ghost":{"selected":"A","correct":true}}', questions),{});
});
test('stats count scored answers separately from bookmarks and reveals', () => {
  assert.deepEqual(progressStats({one:{correct:false},two:{revealed:true},three:{bookmarked:true}}),{answered:1,correct:0,bookmarked:1,accuracy:0});
});
test('formatProseBlocks reflows wrapped OCR text, highlights educational objective, and strips boilerplate', () => {
  const blocks = formatProseBlocks('First line of\na wrapped sentence.\n(Choice A) Distractor note.\nEducational objective:\nKey takeaway\nfor practice.\nTime Spent: 12 seconds\nCopyright © UWorld');
  assert.deepEqual(blocks, [
    {kind:'p', text:'First line of a wrapped sentence.'},
    {kind:'p', text:'(Choice A) Distractor note.'},
    {kind:'objective', text:'Key takeaway for practice.'},
  ]);
  const exBlocks = formatProseBlocks('Stem text.\n[Exhibit — Chest X-ray: Left lower lobe infiltrate.]');
  assert.deepEqual(exBlocks, [
    {kind:'p', text:'Stem text.'},
    {kind:'exhibit', text:'Exhibit — Chest X-ray: Left lower lobe infiltrate.'},
  ]);
});
