// 화면의 상태와 서버 호출. App과 parts는 이 값을 받아 그린다
import {useEffect, useRef, useState} from 'react';

import {DEMOS, EMPTY_FACTS, EMPTY_PETITION, EMPTY_REPLY, FACILITY, PETITION_DEMO, sentences} from './data.js';

// 서버 오류의 칸 이름 → 화면의 이름
const NAMES = {
  address: '주소', text: '상황', owner_tag: '표찰 회사', reply_text: '답변 원문', quote: '근거 문장',
  from_agency: '답변 기관', named_agency: '안내한 기관',
  occurred_at: '언제', requested_action: '바라는 조치', immediate_danger: '현재 위험',
};

async function call(tool, args, signal) {
  // 무료 서버가 깨어나는 시간을 포함한다. 빌더의 제한시간과는 별개다.
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), tool === 'chat' ? 180000 : 90000);
  let res, body;
  try {
    res = await fetch('/api/' + tool, {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(args), signal: signal ? AbortSignal.any([signal, controller.signal]) : controller.signal});
    body = await res.json();
  } catch {
    throw new Error(controller.signal.aborted ? '응답이 늦어요. 잠시 뒤 다시 확인해 주세요.' : '서버 연결을 확인해 주세요. 입력은 남아 있어요.');
  } finally {
    clearTimeout(timer);
  }
  if (!res.ok || !(body.display_markdown || body.reply)) {
    const message = String(body.message || body.error || `서버 오류 ${res.status}`);
    throw new Error(message.replace(/^\w+(?=:)/, key => NAMES[key] || key));
  }
  return body;
}

export const loadBasis = ids => call('get_basis', {basis_ids: ids});

/** 화면의 답변 값 → 도구 입력 */
const toReply = r => ({
  reply_text: r.reply_text, quote: r.quote, from_agency: r.from_agency, disposition: r.disposition, channel: r.channel,
  transferred: r.transferred, ...(r.named_agency.trim() && {named_agency: r.named_agency.trim()}),
  claimed: {road: r.claimed_road, place: r.claimed_place,
    ...(r.claimed_owner_tag.trim() && {owner_tag: r.claimed_owner_tag.trim()})},
});

const toFacts = ({owner_tag, ...facts}) =>
  facts.facility === '전주통신주' ? {...facts, owner_tag: owner_tag.trim()} : facts;

const job = ({facts, reply, history = []}, tag) =>
  reply ? {tool: 'judge_reply', args: {facts, reply, history}, tag} : {tool: 'route_report', args: facts, tag};

const given = values => Object.fromEntries(Object.entries(values).filter(([, v]) => v != null));

export function toPetition({text, address, occurred_at, requested_action, immediate_danger}, reply, history) {
  const args = given({text, address, occurred_at, requested_action, immediate_danger});
  if (reply && !immediate_danger) {
    const {reply_text, from_agency, disposition, transferred, channel, quote, named_agency} = reply;
    args.reply = {reply_text, from_agency, disposition, transferred, channel,
      ...(quote.trim() && {quote}), ...(named_agency.trim() && {named_agency})};
    if (history.length) args.history = history;
  }
  return args;
}

export function fromPetition({reply, history, ...petition}) {
  // 긴급 응답에서 서버가 사용하지 않은 회신·기록은 검증된 입력이 아니다.
  const hasReply = !petition.immediate_danger && Boolean(reply) && typeof reply === 'object' && !Array.isArray(reply);
  return {
    petition: {...EMPTY_PETITION, ...given(petition)},
    reply: {...EMPTY_REPLY, disposition: '불명', ...(hasReply && given(reply))},
    history: !petition.immediate_danger && Array.isArray(history) ? history : [],
    hasReply,
  };
}

export function useDesk() {
  const [hasChat, setHasChat] = useState(false);
  const [mode, setMode] = useState('petition'); // petition | new | reply | chat
  const [filled, setFilled] = useState('petition'); // 입력 칸에 마지막으로 채운 쪽
  const [facts, setFacts] = useState(EMPTY_FACTS);
  const [facilityReply, setFacilityReply] = useState(EMPTY_REPLY);
  const [facilityHistory, setFacilityHistory] = useState([]);
  const [petition, setPetition] = useState(EMPTY_PETITION);
  const [petitionReply, setPetitionReply] = useState({...EMPTY_REPLY, disposition: '불명'});
  const [petitionHistory, setPetitionHistory] = useState([]);
  const [hasPetitionReply, setHasPetitionReply] = useState(false);
  const [errors, setErrors] = useState({});
  const [entry, setEntry] = useState(null); // {id, ask, result}
  const [say, setSay] = useState('');
  const [talk, setTalk] = useState([]);
  const seq = useRef(0);
  const busy = useRef(0); // 기다리는 요청의 번호
  const request = useRef(null);
  const last = useRef(null);
  const beforeCompare = useRef(null);
  const replyInput = useRef(null);
  const agencyInput = useRef(null);
  const petitionInput = useRef(null);
  const [reply, setReply] = mode === 'petition' ? [petitionReply, setPetitionReply] : [facilityReply, setFacilityReply];
  const [history, setHistory] = mode === 'petition' ? [petitionHistory, setPetitionHistory] : [facilityHistory, setFacilityHistory];

  useEffect(() => { fetch('/healthz').then(r => r.json()).then(h => setHasChat(h.chat)).catch(() => {}); }, []);

  const result = entry?.result || {kind: 'idle'};

  // 기다리는 동안의 새 요청은 받지 않는다. 지운 뒤에 온 응답은 버린다
  const ask = async (label, work) => {
    if (busy.current) return;
    const id = busy.current = ++seq.current;
    request.current = new AbortController();
    last.current = {label, work};
    setEntry({id, ask: label, result: {kind: 'loading'}});
    let next;
    try {
      next = {kind: 'cards', items: await work(() => busy.current === id, request.current.signal)};
    } catch (e) {
      next = {kind: 'error', message: e.message};
    }
    if (busy.current !== id) return;
    busy.current = 0;
    setEntry({id, ask: label, result: next});
  };

  const show = (label, jobs) => ask(label, (_, signal) => Promise.all(jobs.map(async j => ({out: await call(j.tool, j.args, signal), tag: j.tag}))));

  const leaveResult = () => {
    busy.current = 0;
    request.current?.abort();
    setEntry(null);
    last.current = null;
  };

  /** 도구 입력(시연, 말로 입력 결과)을 입력 칸에 채운다 */
  const fill = ({facts: f, reply: r, history: h = []}) => {
    setFacts({...EMPTY_FACTS, place: '모름', owner_tag: '모름', ...given(f)});
    setFacilityHistory(h || []); // AI가 null을 보낼 수 있다
    setFacilityReply(r ? {...EMPTY_REPLY, ...given(r), claimed_road: r.claimed?.road || '모름', claimed_place: r.claimed?.place || '모름',
      claimed_owner_tag: r.claimed?.owner_tag || ''}
      : EMPTY_REPLY);
    setErrors({});
    const kind = r ? 'reply' : 'new';
    setFilled(kind);
    return kind;
  };

  const fillPetition = args => {
    const fields = fromPetition(args);
    setPetition(fields.petition);
    setPetitionReply(fields.reply);
    setPetitionHistory(fields.history);
    setHasPetitionReply(fields.hasReply);
    setErrors({});
    setFilled('petition');
  };

  const runPetitionDemo = () => {
    if (busy.current) return;
    fillPetition(PETITION_DEMO);
    setMode('petition');
    show('예시 · 서울 용두동 가로수', [{tool: 'prepare_petition', args: PETITION_DEMO}]);
  };

  const runDemo = demo => {
    if (busy.current) return;
    setMode(fill(demo));
    show(`예시 · ${demo.label}`, [job(demo)]);
  };

  const compare = () => {
    if (busy.current) return;
    if (entry?.ask !== '예시 · 면·동 비교') beforeCompare.current = {entry, retry: last.current};
    show('예시 · 면·동 비교', DEMOS.filter(d => d.tag).map(d => job(d, d.tag)));
  };
  const returnToInput = () => {
    const previous = beforeCompare.current;
    leaveResult();
    setEntry(previous?.entry || null);
    last.current = previous?.retry || null;
  };

  /** 답변에 꼭 필요한 칸이 비었으면 그 칸에 알리고 true */
  const missing = () => {
    const found = {
      ...(!reply.reply_text.trim() && {reply_text: '답변 원문을 붙여 넣어 주세요'}),
      ...(!reply.from_agency.trim() && {from_agency: '답변한 기관을 적어 주세요'}),
    };
    setErrors(found);
    if (found.reply_text) replyInput.current?.focus();
    else if (found.from_agency) agencyInput.current?.focus();
    return Object.keys(found).length > 0;
  };

  const submit = () => {
    if (mode === 'petition') {
      if (!petition.text.trim()) {
        setErrors({text: '어떤 일이 있었는지 적어 주세요'});
        petitionInput.current?.focus();
        return;
      }
      if (hasPetitionReply && !petition.immediate_danger && missing()) return;
      show(`생활민원 · ${petition.address || '위치 확인 필요'}`, [{tool: 'prepare_petition',
        args: toPetition(petition, hasPetitionReply ? reply : null, history)}]);
      return;
    }
    if (mode === 'reply' && missing()) return;
    const label = [FACILITY.find(f => f.value === facts.facility)?.label, facts.address || '주소 없음',
      mode === 'reply' && `답변: ${reply.from_agency}`].filter(Boolean).join(' · ');
    show(label, [job({facts: toFacts(facts), history, reply: mode === 'reply' ? toReply(reply) : undefined})]);
  };

  const send = () => {
    const text = say;
    if (!text.trim()) return;
    const next = [...talk, {role: 'user', text}];
    ask(text, async (isCurrent, signal) => {
      const out = await call('chat', {messages: next}, signal);
      if (!isCurrent()) return [];
      setTalk([...next, {role: 'assistant', text: out.reply || out.display_markdown}]);
      setSay(now => (now === text ? '' : now)); // 기다리며 새로 쓴 글은 남긴다
      // AI가 뽑은 사실을 입력 칸에도 채워, 고칠 때 같은 건을 고친다
      if (out.tool === 'judge_reply') fill(out.args);
      if (out.tool === 'route_report') fill({facts: out.args});
      if (out.tool === 'prepare_petition') fillPetition(out.args);
      return [{out}];
    });
  };

  const reset = () => {
    leaveResult();
    beforeCompare.current = null;
    fill({facts: EMPTY_FACTS});
    fillPetition(EMPTY_PETITION);
    setFilled(mode === 'petition' ? 'petition' : 'new');
    setMode(m => (m === 'chat' || m === 'petition' ? m : 'new'));
    setEntry(null);
    setSay('');
    setTalk([]);
  };

  const clear = key => setErrors(({[key]: _, ...rest}) => rest);
  const set = (setter, key) => value => { leaveResult(); setter(v => ({...v, [key]: value})); clear(key); };

  // 답변 원문이 바뀌면 근거 문장 목록도 바뀐다. 고른 문장이 그대로 남아 있을 때만 유지한다
  const setReplyText = text => {
    leaveResult();
    setReply(r => {
      const all = sentences(text);
      return {...r, reply_text: text, quote: all.includes(r.quote) ? r.quote : all[0] || ''};
    });
    clear('reply_text');
  };

  const addHistory = () => {
    if (missing()) return false;
    leaveResult();
    const {from_agency, disposition, transferred, named_agency, channel, quote} = reply;
    setHistory([...history, {from_agency, disposition, transferred, named_agency, channel, quote}]);
    setReply({...EMPTY_REPLY, disposition: mode === 'petition' ? '불명' : disposition, channel});
    replyInput.current?.focus();
    return true;
  };

  return {
    hasChat, mode, setMode: value => { leaveResult(); setMode(value); }, filled, facts, setFact: key => set(setFacts, key), reply,
    petition, setPetitionField: key => set(setPetition, key), petitionInput, runPetitionDemo, hasPetitionReply,
    setHasPetitionReply: value => { leaveResult(); setHasPetitionReply(value); setErrors({}); },
    setReplyField: key => set(setReply, key), setReplyText, errors, replyInput, agencyInput, history, addHistory,
    removeHistory: i => { leaveResult(); setHistory(history.filter((_, n) => n !== i)); },
    entry, result, say, setSay, send, runDemo, compare, submit, reset, returnToInput, cancel: leaveResult,
    retry: () => last.current && ask(last.current.label, last.current.work),
    isBusy: result.kind === 'loading', isPair: result.kind === 'cards' && result.items.length > 1,
  };
}
