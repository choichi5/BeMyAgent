const option = (value, label = value) => ({value, label});

export const FACILITY = [
  option('보도도로', '보도·도로'), option('가로등'), option('신호표지', '신호기·안전표지'),
  option('전주통신주', '전주·통신주'), option('방치폐기물', '방치 폐기물'),
];
export const PLACE = [option('도로'), option('단지안', '아파트 단지 안'), option('사유지', '개인 땅'), option('공공장소'), option('모름')];
const ROADS = [
  option('국도'), option('국도예외', '우회국도·지정국도'), option('지방도'), option('국지도', '국가지원지방도'),
  option('특광역시도', '특별·광역시도'), option('시군구도', '시·군·구도'),
];
export const ROAD = [option('모름'), ...ROADS];
export const CLAIMED_ROAD = [option('모름', '언급 없음'), ...ROADS];
export const CLAIMED_PLACE = [option('모름', '언급 없음'), ...PLACE.slice(0, -1)];
export const DISPOSITION = [option('소관아님', '소관 아님'), option('처리'), option('보류', '보완 요청'), option('불명')];
export const CHANNEL = [option('전자', '온라인 (국민신문고·앱)'), option('서면', '우편·공문'), option('전화')];

export const EMPTY_FACTS = {facility: '보도도로', address: '', place: '도로', road: '모름', owner_tag: '', text: ''};
export const EMPTY_REPLY = {
  reply_text: '', quote: '', from_agency: '', disposition: '소관아님', transferred: false, named_agency: '',
  channel: '전자', claimed_road: '모름', claimed_place: '모름', claimed_owner_tag: '',
};
export const EMPTY_PETITION = {text: '', address: '', occurred_at: '', requested_action: '', immediate_danger: false};
export const PETITION_DEMO = {
  text: '가로수 가지가 보행로를 가려서 지나가기 불편해요.', address: '서울특별시 동대문구 용두동',
  occurred_at: '', requested_action: '가지 상태와 보행 공간을 확인하고 정비해 주세요.', immediate_danger: false,
};

/** 서버가 제공한 공식 주소만 클릭할 수 있게 한다. */
export function isOfficialUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === 'https:' && !url.username && !url.password && !url.port &&
      ['www.law.go.kr', 'www.safetyreport.go.kr', 'smartreport.seoul.go.kr', 'www.epeople.go.kr'].includes(url.hostname);
  } catch {
    return false;
  }
}

// 시연 시나리오. 한빛시는 가상의 도시다
export const NO = '해당 구간은 지방도로 우리 시 소관이 아니므로 경기도청에 문의하시기 바랍니다.';
const walk = address => ({facility: '보도도로', address, place: '도로', road: '모름', text: '보도블록이 깨져서 휠체어가 못 지나가요'});
const cityNo = {reply_text: NO, quote: NO, from_agency: '시청', disposition: '소관아님', transferred: false,
  named_agency: '경기도청', channel: '전자', claimed: {road: '지방도'}};
const POLICE = '신호기 관리는 경찰서 위탁 사무이므로 경찰서에 문의하시기 바랍니다.';

export const DEMOS = [
  {id: '1', label: '첫 신고', facts: walk('경기도 한빛시 새솔동 12')},
  {id: '2a', label: '면 지역', facts: walk('경기도 한빛시 솔내면 34'), reply: cityNo, tag: '면 지역 · 솔내면 34'},
  {id: '2b', label: '동 지역', facts: walk('경기도 한빛시 새솔동 12'), reply: cityNo, tag: '동 지역 · 새솔동 12'},
  {id: '3', label: '핑퐁',
    facts: {facility: '신호표지', address: '경기도 한빛시 새솔동 12', place: '도로', road: '모름', text: '신호등이 꺼져 있어요'},
    history: [{from_agency: '경찰서', disposition: '소관아님', transferred: true, named_agency: '시청', channel: '전자', quote: '신호기는 시청 소관'}],
    reply: {reply_text: POLICE, quote: POLICE, from_agency: '시청', disposition: '소관아님', transferred: false,
      named_agency: '경찰서', channel: '전자', claimed: {}}},
];

export const sentences = s =>
  [...new Set((s.match(/[^.?!\n]+[.?!]*["'”’)]*/g) || []).map(x => x.trim()).filter(Boolean))];
