// 시작 틀: astryx template contact-form (Center → VStack → Section, gap 6)
import {useEffect, useRef, useState} from 'react';
import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {Card} from '@astryxdesign/core/Card';
import {Center} from '@astryxdesign/core/Center';
import {CheckboxInput} from '@astryxdesign/core/CheckboxInput';
import {Divider} from '@astryxdesign/core/Divider';
import {Grid} from '@astryxdesign/core/Grid';
import {Heading} from '@astryxdesign/core/Heading';
import {HStack, VStack} from '@astryxdesign/core/Layout';
import {List, ListItem} from '@astryxdesign/core/List';
import {Section} from '@astryxdesign/core/Section';
import {SegmentedControl, SegmentedControlItem} from '@astryxdesign/core/SegmentedControl';
import {Selector} from '@astryxdesign/core/Selector';
import {Spinner} from '@astryxdesign/core/Spinner';
import {Text} from '@astryxdesign/core/Text';
import {TextArea} from '@astryxdesign/core/TextArea';
import {TextInput} from '@astryxdesign/core/TextInput';

import ResultCard, {Markdown} from './ResultCard.jsx';
import {CHANNEL, CLAIMED_PLACE, CLAIMED_ROAD, DEMOS, DISPOSITION, EMPTY_FACTS, EMPTY_REPLY, FACILITY, PLACE, ROAD,
  sentences} from './data.js';

async function call(tool, args) {
  const res = await fetch('/api/' + tool, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(args)});
  const body = await res.json();
  if (!res.ok) throw new Error(body.message || body.error || res.status);
  return body;
}

const loadBasis = ids => call('get_basis', {basis_ids: ids});

/** 화면의 답변 값 → 도구 입력 */
const toReply = r => ({
  reply_text: r.reply_text, quote: r.quote, from_agency: r.from_agency, disposition: r.disposition, channel: r.channel,
  transferred: r.transferred, ...(r.named_agency.trim() && {named_agency: r.named_agency.trim()}),
  claimed: {road: r.claimed_road, place: r.claimed_place},
});

const toFacts = f => {
  const {owner_tag, ...facts} = f;
  return f.facility === '전주통신주' ? {...facts, owner_tag: owner_tag.trim()} : facts;
};

const job = ({facts, reply, history = []}, tag) =>
  reply ? {tool: 'judge_reply', args: {facts, reply, history}, tag} : {tool: 'route_report', args: facts, tag};

function Chat({onCard, onClear}) {
  const [say, setSay] = useState('');
  const [talk, setTalk] = useState([]);
  const [state, setState] = useState('');
  const [busy, setBusy] = useState(false);

  const send = async () => {
    if (!say.trim()) return;
    const next = [...talk, {role: 'user', text: say}];
    setBusy(true);
    setState('분석 중');
    try {
      const out = await call('chat', {messages: next});
      onCard(out);
      setTalk([...next, {role: 'assistant', text: out.reply || out.display_markdown}]);
      setSay('');
      setState(out.reply ? 'AI 질문 · 판정 아님' : '코드 규칙 판정');
    } catch (e) {
      setState(e.message);
    }
    setBusy(false);
  };

  return (
    <Card padding={5}>
      <VStack gap={3}>
        <TextArea label="말로 입력" description="Anthropic(외부 AI) 전송 · 이름·전화번호 제외" rows={3} htmlMaxLength={4000}
          placeholder="경기도 한빛시 새솔동 12, 보도블록 파손. 시청 답변: “…”" value={say} onChange={setSay} />
        <HStack gap={2} vAlign="center" wrap="wrap">
          <Button label="분석" variant="primary" isLoading={busy} onClick={send} />
          <Button label="새 대화" variant="ghost" isDisabled={busy}
            onClick={() => { setTalk([]); setSay(''); setState('새 대화'); onClear(); }} />
          <Text type="supporting" color="secondary" aria-live="polite" data-testid="chat-state">{state}</Text>
        </HStack>
      </VStack>
    </Card>
  );
}

function Result({result}) {
  if (result.kind === 'loading') return <Center><Spinner label="확인 중" /></Center>;
  if (result.kind === 'error') return <Banner status="error" title="확인 실패" description={result.message} />;
  if (result.kind === 'idle') {
    return <Card variant="muted" padding={6}><Center><Text color="secondary">시연 선택 또는 입력 후 확인</Text></Center></Card>;
  }
  return (
    <Grid columns={{minWidth: result.items.length > 1 ? 360 : 280, max: result.items.length}} gap={4} align="start">
      {result.items.map(({out, tag}, i) => {
        if (out.reply) {
          return <Banner key={result.seq} status="info" title="AI 질문" description={out.reply} />;
        }
        if (out.tool === 'get_basis') {
          return <Card key={result.seq} padding={5}><Markdown markdown={out.display_markdown} /></Card>;
        }
        return <ResultCard key={`${result.seq}-${i}`} out={out} tag={tag} loadBasis={loadBasis} />;
      })}
    </Grid>
  );
}

export default function App() {
  const [hasChat, setHasChat] = useState(false);
  const [mode, setMode] = useState('new');
  const [facts, setFacts] = useState(EMPTY_FACTS);
  const [reply, setReply] = useState(EMPTY_REPLY);
  const [history, setHistory] = useState([]);
  const [result, setResult] = useState({kind: 'idle'});
  const seq = useRef(0);
  const replyInput = useRef(null);
  const outBox = useRef(null);

  // 휴대폰처럼 결과가 화면 아래에 있으면 결과로 내려간다
  useEffect(() => {
    if (result.kind === 'cards' && outBox.current.getBoundingClientRect().top > window.innerHeight * 0.7) {
      outBox.current.scrollIntoView();
    }
  }, [result]);

  useEffect(() => { fetch('/healthz').then(r => r.json()).then(h => setHasChat(h.chat)).catch(() => {}); }, []);

  const set = (setter, key) => value => setter(v => ({...v, [key]: value}));
  // 답변 원문이 바뀌면 근거 문장 목록도 바뀐다. 고른 문장이 원문에 남아 있으면 유지한다
  const setReplyText = text => setReply(r => ({
    ...r, reply_text: text, quote: r.quote && text.includes(r.quote) ? r.quote : sentences(text)[0] || '',
  }));
  const quotes = sentences(reply.reply_text);
  if (reply.quote && !quotes.includes(reply.quote)) quotes.unshift(reply.quote);

  const show = async jobs => {
    const mine = ++seq.current; // 늦게 온 지난 응답은 버린다
    setResult({kind: 'loading'});
    try {
      const outs = await Promise.all(jobs.map(j => call(j.tool, j.args)));
      if (mine === seq.current) setResult({kind: 'cards', seq: mine, items: outs.map((out, i) => ({out, tag: jobs[i].tag}))});
    } catch (e) {
      if (mine === seq.current) setResult({kind: 'error', message: e.message});
    }
  };

  const runDemo = demo => {
    setFacts({...EMPTY_FACTS, ...demo.facts});
    setHistory(demo.history || []);
    setReply(demo.reply ? {...EMPTY_REPLY, ...demo.reply, claimed_road: demo.reply.claimed.road || '모름'} : EMPTY_REPLY);
    setMode(demo.reply ? 'reply' : 'new');
    show([job(demo)]);
  };

  const submit = () => show([job({facts: toFacts(facts), history, reply: mode === 'reply' ? toReply(reply) : undefined})]);

  const addHistory = () => {
    if (!reply.from_agency || !reply.reply_text) return replyInput.current?.focus();
    const {from_agency, disposition, transferred, named_agency, channel, quote} = reply;
    setHistory([...history, {from_agency, disposition, transferred, named_agency, channel, quote}]);
    setReply({...EMPTY_REPLY, disposition, channel});
    replyInput.current?.focus();
  };

  const reset = () => {
    seq.current++;
    setFacts(EMPTY_FACTS);
    setReply(EMPTY_REPLY);
    setHistory([]);
    setResult({kind: 'idle'});
  };

  const isPair = result.kind === 'cards' && result.items.length > 1;
  const form = (
    <Card padding={5}>
      <VStack gap={4} data-testid="form">
        <SegmentedControl label="작업" value={mode} onChange={setMode} layout="fill">
          <SegmentedControlItem value="new" label="신고" />
          <SegmentedControlItem value="reply" label="답변 확인" />
        </SegmentedControl>
        <Selector label="시설" options={FACILITY} value={facts.facility} onChange={set(setFacts, 'facility')} />
        <TextInput label="주소" placeholder="시·도부터 동·읍·면까지" value={facts.address} onChange={set(setFacts, 'address')} />
        <Grid columns={{minWidth: 150}} gap={3}>
          <Selector label="위치" options={PLACE} value={facts.place} onChange={set(setFacts, 'place')} />
          <Selector label="도로 종류" options={ROAD} value={facts.road} onChange={set(setFacts, 'road')} />
        </Grid>
        {facts.facility === '전주통신주' &&
          <TextInput label="표찰 회사" placeholder="모르면 비움" value={facts.owner_tag} onChange={set(setFacts, 'owner_tag')} />}
        <TextArea label="상황" rows={2} htmlMaxLength={4000} placeholder="보도블록 파손, 휠체어 통행 불가" value={facts.text}
          onChange={set(setFacts, 'text')} />

        {mode === 'reply' && (
          <VStack gap={4}>
            <Divider />
            <Heading level={3}>받은 답변</Heading>
            {history.length > 0 && (
              <List density="compact" hasDividers data-testid="history">
                {history.map((h, i) => (
                  <ListItem key={i} label={h.from_agency} description={`${h.quote || h.disposition}${h.transferred ? ' · 이송' : ''}`}
                    endContent={<Button label={`${i + 1}번 기록 삭제`} size="sm" variant="ghost"
                      onClick={() => setHistory(history.filter((_, n) => n !== i))}>삭제</Button>} />
                ))}
              </List>
            )}
            <TextArea ref={replyInput} label="답변 원문" description="이름·전화번호 제외" rows={3} htmlMaxLength={4000}
              value={reply.reply_text} onChange={setReplyText} />
            <Selector label="근거 문장" placeholder="원문 입력 후 선택" options={quotes} value={reply.quote || undefined}
              onChange={set(setReply, 'quote')} />
            <Grid columns={{minWidth: 150}} gap={3}>
              <TextInput label="답변 기관" placeholder="시청" value={reply.from_agency} onChange={set(setReply, 'from_agency')} />
              <TextInput label="지목 기관" placeholder="경기도청" value={reply.named_agency} onChange={set(setReply, 'named_agency')} />
              <Selector label="답변 뜻" options={DISPOSITION} value={reply.disposition} onChange={set(setReply, 'disposition')} />
              <Selector label="접수 경로" options={CHANNEL} value={reply.channel} onChange={set(setReply, 'channel')} />
              <Selector label="답변 속 도로" options={CLAIMED_ROAD} value={reply.claimed_road} onChange={set(setReply, 'claimed_road')} />
              <Selector label="답변 속 위치" options={CLAIMED_PLACE} value={reply.claimed_place} onChange={set(setReply, 'claimed_place')} />
            </Grid>
            <CheckboxInput label="다른 기관으로 이송" value={reply.transferred} onChange={set(setReply, 'transferred')} />
            <HStack><Button label="기록에 추가" size="sm" onClick={addHistory} /></HStack>
          </VStack>
        )}

        <HStack gap={2}>
          <Button label="확인" variant="primary" onClick={submit} />
          <Button label="초기화" variant="ghost" onClick={reset} />
        </HStack>
      </VStack>
    </Card>
  );
  const out = <VStack ref={outBox} data-testid="out" aria-live="polite"><Result result={result} /></VStack>;

  return (
    <Center axis="horizontal" role="main">
      <Section width="100%" maxWidth={1120} padding={4} paddingBlock={8} variant="transparent">
        <VStack gap={6}>
          <VStack gap={1}>
            <Heading level={1}>민원 핑퐁 종결자</Heading>
            <Text color="secondary">“소관 아님” 답변 확인 · 다음 글 작성</Text>
          </VStack>
          <HStack gap={2} wrap="wrap" vAlign="center">
            <Text type="label" color="secondary">시연</Text>
            {DEMOS.map(d => <Button key={d.id} label={d.label} size="sm" onClick={() => runDemo(d)} />)}
            <Button label="면·동 비교" size="sm" variant="primary"
              onClick={() => show(DEMOS.filter(d => d.tag).map(d => job(d, d.tag)))} />
            <Text type="supporting" color="secondary">한빛시 = 가상 도시</Text>
          </HStack>
          {hasChat && <Chat
            onCard={card => { setResult({kind: 'cards', seq: ++seq.current, items: [{out: card}]}); }}
            onClear={() => { seq.current++; setResult({kind: 'idle'}); }} />}
          {/* 비교 중에는 카드 두 장이 넓게 먼저 오고 입력은 아래로 간다 */}
          {isPair
            ? <VStack gap={6}>{out}{form}</VStack>
            : <Grid columns={{minWidth: 400, max: 2}} gap={4} align="start">{form}{out}</Grid>}
          <Text type="supporting" color="secondary">접수 대행 아님 · 법적 판단 아님 · 입력 저장 없음 · 판정은 코드 규칙</Text>
        </VStack>
      </Section>
    </Center>
  );
}
