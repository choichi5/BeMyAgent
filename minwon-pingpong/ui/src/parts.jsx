// 화면 조각: 머리글, 예시 버튼, 입력 칸, 결과
import {useEffect, useRef, useState} from 'react';
import {AlertDialog} from '@astryxdesign/core/AlertDialog';
import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {Card} from '@astryxdesign/core/Card';
import {Center} from '@astryxdesign/core/Center';
import {CheckboxInput} from '@astryxdesign/core/CheckboxInput';
import {Collapsible} from '@astryxdesign/core/Collapsible';
import {Grid} from '@astryxdesign/core/Grid';
import {Heading} from '@astryxdesign/core/Heading';
import {useAnnounce} from '@astryxdesign/core/hooks';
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
import {loadBasis} from './desk.js';
import {CHANNEL, CLAIMED_PLACE, CLAIMED_ROAD, DEMOS, DISPOSITION, FACILITY, NO, PLACE, ROAD, sentences} from './data.js';

const PRIVACY = 'Anthropic(외부 AI) 전송 · 이름·전화번호 제외';
const bad = message => (message ? {type: 'error', message} : undefined);

export function Page({width, children}) {
  return (
    <Center axis="horizontal" role="main">
      <Section width="100%" maxWidth={width} padding={4} paddingBlock={5} variant="transparent">
        <VStack gap={4}>{children}</VStack>
      </Section>
    </Center>
  );
}

export function Title() {
  return (
    <VStack gap={1}>
      <Heading level={1}>민원 핑퐁 종결자</Heading>
      <Text color="secondary">“소관 아님” 답변 확인 · 다음 글 작성</Text>
    </VStack>
  );
}

export function DemoBar({desk}) {
  return (
    <HStack gap={2} wrap="wrap" vAlign="center">
      <Text type="label" color="secondary">예시</Text>
      {DEMOS.map(d => <Button key={d.id} label={d.label} onClick={() => desk.runDemo(d)} />)}
      <Button label="면·동 비교" onClick={desk.compare} />
      <Text type="supporting" color="secondary">한빛시 = 가상 도시</Text>
    </HStack>
  );
}

export function Footer() {
  return <Text type="supporting" color="secondary">접수 대행 아님 · 법적 판단 아님 · 입력 저장 없음 · 판정은 코드 규칙</Text>;
}

/** 지우기 전에 한 번 묻는다 */
function Wipe({desk, label}) {
  const [isOpen, setOpen] = useState(false);
  return (
    <>
      <Button label={label} variant="ghost" size="lg" onClick={() => setOpen(true)} />
      <AlertDialog isOpen={isOpen} onOpenChange={setOpen} title="모두 지울까요?" description="입력과 결과가 사라집니다."
        cancelLabel="취소" actionLabel="지우기" onAction={() => { desk.reset(); setOpen(false); }} />
    </>
  );
}

function ModeSwitch({desk}) {
  return (
    <SegmentedControl label="입력 방식" value={desk.mode} onChange={desk.setMode} layout="fill" size="lg">
      <SegmentedControlItem value="new" label="처음 신고" />
      <SegmentedControlItem value="reply" label="답변 받음" />
      {desk.hasChat && <SegmentedControlItem value="chat" label="말로 입력" />}
    </SegmentedControl>
  );
}

function Basics({desk}) {
  const {facts, setFact} = desk;
  return (
    <VStack gap={3}>
      <Selector label="시설" options={FACILITY} value={facts.facility} onChange={setFact('facility')} />
      <TextInput label="주소" placeholder="예: 경기도 한빛시 새솔동 12" description="시·도부터 동·읍·면까지" maxLength={200}
        value={facts.address} onChange={setFact('address')} />
      <TextArea label="상황" rows={2} htmlMaxLength={4000} placeholder="예: 보도블록 파손, 휠체어 통행 불가"
        value={facts.text} onChange={setFact('text')} />
      <Grid columns={{minWidth: 150}} gap={3}>
        <Selector label="위치" options={PLACE} value={facts.place} onChange={setFact('place')} />
        <Selector label="도로 종류" options={ROAD} value={facts.road} onChange={setFact('road')} />
      </Grid>
      {facts.facility === '전주통신주' &&
        <TextInput label="표찰 회사" placeholder="모르면 비움" maxLength={50} value={facts.owner_tag}
          onChange={setFact('owner_tag')} />}
    </VStack>
  );
}

/** 답변 칸. 판정에 보내는 앞선 답변은 늘 보인다 */
function Reply({desk}) {
  const {reply, setReplyField, errors, history} = desk;
  const announce = useAnnounce();
  const quotes = sentences(reply.reply_text);
  if (reply.quote && !quotes.includes(reply.quote)) quotes.unshift(reply.quote);
  const detail = [
    reply.transferred && '이송',
    reply.channel !== '전자' && CHANNEL.find(c => c.value === reply.channel)?.label,
    reply.claimed_place !== '모름' && reply.claimed_place,
  ].filter(Boolean);
  return (
    <VStack gap={3}>
      <TextArea ref={desk.replyInput} label="답변 원문" description="그대로 붙여 넣기 · 이름·전화번호 제외" rows={3}
        htmlMaxLength={4000} value={reply.reply_text} onChange={desk.setReplyText} status={bad(errors.reply_text)} />
      <Selector label="근거 문장" placeholder="원문 입력 후 선택" options={quotes} value={reply.quote || undefined}
        onChange={setReplyField('quote')} />
      <Grid columns={{minWidth: 150}} gap={3}>
        <TextInput ref={desk.agencyInput} label="답변 기관" placeholder="예: 시청" maxLength={100} value={reply.from_agency}
          onChange={setReplyField('from_agency')} status={bad(errors.from_agency)} />
        <Selector label="답변 결론" options={DISPOSITION} value={reply.disposition} onChange={setReplyField('disposition')} />
        <TextInput label="안내한 기관" placeholder="예: 경기도청" maxLength={100} value={reply.named_agency}
          onChange={setReplyField('named_agency')} />
        <Selector label="답변 속 도로" options={CLAIMED_ROAD} value={reply.claimed_road} onChange={setReplyField('claimed_road')} />
      </Grid>
      <Collapsible defaultIsOpen={false}
        trigger={<Text weight="semibold">{['상세 (선택)', ...detail].join(' · ')}</Text>}>
        <VStack gap={3} paddingBlock={2}>
          <Grid columns={{minWidth: 150}} gap={3}>
            <Selector label="접수 경로" options={CHANNEL} value={reply.channel} onChange={setReplyField('channel')} />
            <Selector label="답변 속 위치" options={CLAIMED_PLACE} value={reply.claimed_place}
              onChange={setReplyField('claimed_place')} />
          </Grid>
          <CheckboxInput label="다른 기관으로 넘김(이송)" value={reply.transferred} onChange={setReplyField('transferred')} />
          <HStack><Button label="이 답변을 기록에 추가" onClick={() => desk.addHistory() && announce('기록에 추가했습니다')} /></HStack>
        </VStack>
      </Collapsible>
      {history.length > 0 && (
        <List density="compact" hasDividers data-testid="history" header={<Text type="label">앞선 답변 (함께 확인)</Text>}>
          {history.map((h, i) => (
            <ListItem key={i} label={h.from_agency} description={`${h.quote || h.disposition}${h.transferred ? ' · 이송' : ''}`}
              endContent={<Button label={`${i + 1}번 기록 삭제`} size="sm" variant="ghost"
                onClick={() => desk.removeHistory(i)}>삭제</Button>} />
          ))}
        </List>
      )}
    </VStack>
  );
}

export function InputCard({desk}) {
  return (
    <Card padding={5}>
      <VStack gap={4} data-testid="form">
        <ModeSwitch desk={desk} />
        {desk.mode === 'chat' ? (
          <>
            <TextArea label="말로 입력" description={PRIVACY} rows={6} htmlMaxLength={4000}
              placeholder="상황과 받은 답변을 그대로" value={desk.say} onChange={desk.setSay} />
            <HStack gap={2} hAlign="between">
              <Button label="분석" variant="primary" size="lg" isLoading={desk.isBusy} onClick={desk.send} />
              <Wipe desk={desk} label="새 대화" />
            </HStack>
          </>
        ) : (
          <>
            <Basics desk={desk} />
            {desk.mode === 'reply' && <Reply desk={desk} />}
            <HStack gap={2} hAlign="between">
              <Button label="결과 보기" variant="primary" size="lg" isLoading={desk.isBusy} onClick={desk.submit} />
              <Wipe desk={desk} label="다 지우기" />
            </HStack>
          </>
        )}
      </VStack>
    </Card>
  );
}

/** 결과 한 덩어리 (처음·기다림·오류·카드) */
export function Outcome({desk, onEdit}) {
  const {result, entry, isPair} = desk;
  if (result.kind === 'idle') {
    return (
      <Card variant="muted" padding={6}>
        <VStack gap={1} hAlign="center">
          <Text type="large" weight="bold">“소관 아님” 답을 받았을 때</Text>
          <Text color="secondary">답변 붙여넣기 → 기준 대조 → 다음 글</Text>
        </VStack>
      </Card>
    );
  }
  if (result.kind === 'loading') return <Center><Spinner label="확인 중" /></Center>;
  if (result.kind === 'error') return <Banner status="error" title="확인 실패" description={result.message} />;
  return (
    <VStack gap={3}>
      {isPair
        ? (
          <Card variant="muted" padding={3}>
            <Text display="block"><Text weight="bold">같은 답변 (시청)</Text> “{NO}”</Text>
          </Card>
        )
        : <Text type="supporting" color="secondary" maxLines={2}>{entry.ask}</Text>}
      <Grid columns={{minWidth: 320, max: result.items.length}} gap={4} align="start">
        {result.items.map(({out, tag}, i) => {
          const key = `${entry.id}-${i}`;
          if (out.reply) return <Banner key={key} status="info" title="AI 질문" description={out.reply} />;
          if (out.tool === 'get_basis') return <Card key={key} padding={5}><Markdown markdown={out.display_markdown} /></Card>;
          return <ResultCard key={key} out={out} tag={tag} onEdit={isPair ? undefined : onEdit} loadBasis={loadBasis} />;
        })}
      </Grid>
      <HStack>
        {isPair ? <Button label="새로 입력" onClick={desk.reset} /> : <Button label="내용 수정" onClick={onEdit} />}
      </HStack>
    </VStack>
  );
}

/** 결과가 화면 위로 지나갔거나 아래에 있으면 결과 머리로 옮긴다. 비교는 늘 옮겨 두 카드를 한눈에 보인다 */
export function useReveal(result) {
  const box = useRef(null);
  useEffect(() => {
    if (result.kind !== 'cards' && result.kind !== 'error') return;
    const {top} = box.current.getBoundingClientRect();
    if (result.items?.length > 1 || top < 0 || top > window.innerHeight * 0.6) box.current.scrollIntoView();
  }, [result]);
  return box;
}
