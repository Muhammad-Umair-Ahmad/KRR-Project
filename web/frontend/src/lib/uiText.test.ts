import {describe,expect,it} from 'vitest';
import {answerStatus,evidenceKind} from './uiText';
describe('plain language and uncertainty',()=>{
 it('does not call incomplete results verified or hide missing evidence',()=>{
  expect(answerStatus('partial').label).toBe('Some evidence missing');expect(answerStatus('insufficient').label).toBe('Not enough evidence');expect(answerStatus('needs_clarification').label).toBe('More details needed');expect(answerStatus('complete').label).toBe('Evidence found');
 });
 it('keeps predictions visibly unverified',()=>expect(evidenceKind('predicted')).toBe('Unverified prediction'));
});
