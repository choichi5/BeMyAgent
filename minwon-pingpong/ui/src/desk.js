// 화면의 상태와 서버 호출. App과 parts는 이 값을 받아 그린다
import {useEffect, useRef, useState} from 'react';

import {DEMOS, EMPTY_FACTS, EMPTY_REPLY, FACILITY, sentences} from './data.js';

// 서버 오류의 칸 이름 → 화면의 이름
const NAMES = {
  address: '주소', text: '상황', owner_tag: '표찰 회사', reply_text: '답변 원문', quote: '근거 문장',
  from_agency: '답변 기관', named_agency: '안내한 기관',
};

async function call(tool, args) {
  const res = await fetch('/api/' + tool, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(args)})
    .catch(() => { throw new Error('서버 연결 실패'); });
  const body = await res.json().catch(() => ({}));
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
  claimed: {road: r.claimed_road, place: r.claimed_place},
});

const toFacts = ({owner_tag, ...facts}) =>
  facts.facility === '전주통신주' ? {...facts, owner_tag: owner_tag.trim()} : facts;

const job = ({facts, reply, history = []}, tag) =>
  reply ? {tool: 'judge_reply', args: {facts, reply, history}, tag} : {tool: 'route_report', args: facts, tag};

const given = values => Object.fromEntries(Object.entries(values).filter(([, v]) => v != null));

export function useDesk() {
  const [hasChat, setHasChat] = useState(false);
  const [mode, setMode] = useState('new'); // new | reply | chat
  const [filled, setFilled] = useState('new'); // 입력 칸에 마지막으로 채운 쪽
  const [facts, setFacts] = useState(EMPTY_FACTS);
  const [reply, setReply] = useState(EMPTY_REPLY);
  const [history, setHistory] = useState([]);
  const [errors, setErrors] = useState({});
  const [entry, setEntry] = useState(null); // {id, ask, result}
  const [say, setSay] = useState('');
  const [talk, setTalk] = useState([]);
  const seq = useRef(0);
  const busy = useRef(0); // 기다리는 요청의 번호
  const replyInput = useRef(null);
  const agencyInput = useRef(null);

  useEffect(() => { fetch('/healthz').then(r => r.json()).then(h => setHasChat(h.chat)).catch(() => {}); }, []);

  const result = entry?.result || {kind: 'idle'};

  // 기다리는 동안의 새 요청은 받지 않는다. 지운 뒤에 온 응답은 버린다
  const ask = async (label, work) => {
    if (busy.current) return;
    const id = busy.current = ++seq.current;
    setEntry({id, ask: label, result: {kind: 'loading'}});
    let next;
    try {
      next = {kind: 'cards', items: await work(() => busy.current === id)};
    } catch (e) {
      next = {kind: 'error', message: e.message};
    }
    if (busy.current !== id) return;
    busy.current = 0;
    setEntry({id, ask: label, result: next});
  };

  const show = (label, jobs) => ask(label, () => Promise.all(jobs.map(async j => ({out: await call(j.tool, j.args), tag: j.tag}))));

  /** 도구 입력(시연, 말로 입력 결과)을 입력 칸에 채운다 */
  const fill = ({facts: f, reply: r, history: h = []}) => {
    setFacts({...EMPTY_FACTS, ...given(f)});
    setHistory(h || []); // AI가 null을 보낼 수 있다
    setReply(r ? {...EMPTY_REPLY, ...given(r), claimed_road: r.claimed?.road || '모름', claimed_place: r.claimed?.place || '모름'}
      : EMPTY_REPLY);
    setErrors({});
    const kind = r ? 'reply' : 'new';
    setFilled(kind);
    return kind;
  };

  const runDemo = demo => {
    if (busy.current) return;
    setMode(fill(demo));
    show(`예시 · ${demo.label}`, [job(demo)]);
  };

  const compare = () => show('예시 · 면·동 비교', DEMOS.filter(d => d.tag).map(d => job(d, d.tag)));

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
    if (mode === 'reply' && missing()) return;
    const label = [FACILITY.find(f => f.value === facts.facility)?.label, facts.address || '주소 없음',
      mode === 'reply' && `답변: ${reply.from_agency}`].filter(Boolean).join(' · ');
    show(label, [job({facts: toFacts(facts), history, reply: mode === 'reply' ? toReply(reply) : undefined})]);
  };

  const send = () => {
    const text = say;
    if (!text.trim()) return;
    const next = [...talk, {role: 'user', text}];
    ask(text, async isCurrent => {
      const out = await call('chat', {messages: next});
      if (!isCurrent()) return [];
      setTalk([...next, {role: 'assistant', text: out.reply || out.display_markdown}]);
      setSay(now => (now === text ? '' : now)); // 기다리며 새로 쓴 글은 남긴다
      // AI가 판정한 값을 입력 칸에도 채워, 고칠 때 같은 건을 고친다
      if (out.tool === 'judge_reply') fill(out.args);
      if (out.tool === 'route_report') fill({facts: out.args});
      return [{out}];
    });
  };

  const reset = () => {
    busy.current = 0;
    fill({facts: {}});
    setMode(m => (m === 'chat' ? m : 'new'));
    setEntry(null);
    setSay('');
    setTalk([]);
  };

  const clear = key => setErrors(({[key]: _, ...rest}) => rest);
  const set = (setter, key) => value => { setter(v => ({...v, [key]: value})); clear(key); };

  // 답변 원문이 바뀌면 근거 문장 목록도 바뀐다. 고른 문장이 그대로 남아 있을 때만 유지한다
  const setReplyText = text => {
    setReply(r => {
      const all = sentences(text);
      return {...r, reply_text: text, quote: all.includes(r.quote) ? r.quote : all[0] || ''};
    });
    clear('reply_text');
  };

  const addHistory = () => {
    if (missing()) return false;
    const {from_agency, disposition, transferred, named_agency, channel, quote} = reply;
    setHistory([...history, {from_agency, disposition, transferred, named_agency, channel, quote}]);
    setReply({...EMPTY_REPLY, disposition, channel});
    replyInput.current?.focus();
    return true;
  };

  return {
    hasChat, mode, setMode, filled, facts, setFact: key => set(setFacts, key), reply,
    setReplyField: key => set(setReply, key), setReplyText, errors, replyInput, agencyInput, history, addHistory,
    removeHistory: i => setHistory(history.filter((_, n) => n !== i)),
    entry, result, say, setSay, send, runDemo, compare, submit, reset,
    isBusy: result.kind === 'loading', isPair: result.kind === 'cards' && result.items.length > 1,
  };
}
