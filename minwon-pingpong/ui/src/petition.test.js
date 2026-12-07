import assert from 'node:assert/strict';
import {test} from 'node:test';
import * as data from './data.js';
import * as desk from './desk.js';

test('공식 접수처와 법령의 HTTPS 주소만 링크로 연다', () => {
  assert.equal(typeof data.isOfficialUrl, 'function');
  for (const host of ['www.law.go.kr', 'www.safetyreport.go.kr', 'smartreport.seoul.go.kr', 'www.epeople.go.kr']) {
    assert.equal(data.isOfficialUrl(`https://${host}/`), true, host);
  }
  for (const url of ['https://www.epeople.go.kr.evil.test/', 'https://www.epeople.go.kr@evil.test/',
    'http://www.epeople.go.kr/', 'javascript:alert(1)', 'https://evil.test/', 'https://www.epeople.go.kr:444/']) {
    assert.equal(data.isOfficialUrl(url), false, url);
  }
});

test('생활민원은 원문과 선택한 위험 사실만 보내고 시설을 만들어 넣지 않는다', () => {
  assert.equal(typeof desk.toPetition, 'function');
  const petition = {text: '가로수 가지가 보행로를 가려요.', address: '서울 용두동',
    occurred_at: '', requested_action: '가지 상태를 확인해 주세요.', immediate_danger: false};
  assert.deepEqual(desk.toPetition(petition, null, []), petition);
  assert.equal(desk.toPetition({...petition, immediate_danger: true}, null, []).immediate_danger, true);
});

test('후속 민원은 회신과 기록을 보존하고 빈 인용과 전문 시설 주장 필드는 보내지 않는다', () => {
  assert.equal(typeof desk.toPetition, 'function');
  const reply = {...data.EMPTY_REPLY, reply_text: '담당 부서로 넘겼습니다.', from_agency: '서울시청',
    quote: '', transferred: true, named_agency: '동대문구청', claimed_road: '지방도'};
  const history = [{from_agency: '동대문구청', disposition: '불명', transferred: false, channel: '전자', quote: '확인 중'}];
  const args = desk.toPetition({text: '가로수 가지가 보행로를 가려요.', immediate_danger: false}, reply, history);
  assert.deepEqual(args.reply, {reply_text: reply.reply_text, from_agency: '서울시청', disposition: '소관아님',
    transferred: true, named_agency: '동대문구청', channel: '전자'});
  assert.deepEqual(args.history, history);
  assert.equal(desk.toPetition(args, {...reply, quote: '담당 부서'}, []).reply.quote, '담당 부서');
});

test('현재 급박한 위험은 작성 중인 회신보다 먼저 안내한다', () => {
  const petition = {text: '지금 나무가 쓰러져 사람이 다쳤어요.', immediate_danger: true};
  const args = desk.toPetition(petition, {...data.EMPTY_REPLY, reply_text: '작성 중'}, []);
  assert.deepEqual(args, petition);
});

test('긴급 응답은 서버가 무시한 회신과 기록을 입력에 복원하지 않는다', () => {
  assert.equal(typeof desk.fromPetition, 'function');
  for (const history of ['작성 중', [{from_agency: '이전 기관'}]]) {
    const fields = desk.fromPetition({text: '위험', immediate_danger: true,
      reply: {reply_text: '작성 중'}, history});
    assert.equal(fields.petition.text, '위험');
    assert.equal(fields.petition.immediate_danger, true);
    assert.equal(fields.hasReply, false);
    assert.deepEqual(fields.reply, {...data.EMPTY_REPLY, disposition: '불명'});
    assert.deepEqual(fields.history, []);
  }
});

test('생활민원 입력 복원은 배열이 아닌 기록을 빈 배열로 바꾼다', () => {
  assert.equal(typeof desk.fromPetition, 'function');
  for (const history of ['작성 중', {}, null, undefined]) {
    assert.deepEqual(desk.fromPetition({text: '가로수', history}).history, []);
  }
});

test('일반 후속 민원은 입력 복원 뒤에도 회신과 기록을 유지한다', () => {
  assert.equal(typeof desk.fromPetition, 'function');
  const reply = {reply_text: '확인 중입니다.', from_agency: '구청', disposition: '불명', transferred: false};
  const history = [{from_agency: '시청', disposition: '불명', transferred: false, channel: '전자', quote: '확인 중'}];
  const fields = desk.fromPetition({text: '가로수', immediate_danger: false, reply, history});
  assert.equal(fields.hasReply, true);
  assert.deepEqual(fields.reply, {...data.EMPTY_REPLY, ...reply});
  assert.deepEqual(fields.history, history);
});
