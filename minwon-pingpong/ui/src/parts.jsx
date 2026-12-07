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

import ResultCard, {Markdown, parseCard, sections} from './ResultCard.jsx';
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
    <VStack gap={2}>
      <Text type="label" color="accent">생활민원부터 받은 답변까지</Text>
      <Heading level={1}>민원 핑퐁 종결자</Heading>
      <Text color="secondary">어디에, 무엇을 요청할지. 다음 글을 함께 준비해요.</Text>
    </VStack>
  );
}

export function DemoBar({desk}) {
  return (
    <Section variant="muted" padding={4}>
      <HStack gap={3} wrap="wrap" vAlign="center" hAlign="between">
        <VStack gap={1}>
          <Text weight="semibold">같은 답변인데, 요청은 달라요</Text>
          <Text type="supporting" color="secondary">주소의 면·동만 바꿔 확인 · 한빛시는 가상 도시</Text>
        </VStack>
        <HStack gap={2} wrap="wrap" vAlign="center">
          <Button label="면·동 비교" variant="primary" onClick={desk.compare} isDisabled={desk.isBusy} />
          <Button label="가로수 민원" onClick={desk.runPetitionDemo} isDisabled={desk.isBusy} />
          {DEMOS.map(d => <Button key={d.id} label={d.label} onClick={() => desk.runDemo(d)} isDisabled={desk.isBusy} />)}
        </HStack>
      </HStack>
    </Section>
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
  const isFacility = desk.mode === 'new' || desk.mode === 'reply';
  return (
    <VStack gap={3}>
      <SegmentedControl label="입력 방식" value={isFacility ? 'facility' : desk.mode}
        onChange={value => desk.setMode(value === 'facility' ? 'reply' : value)} layout="fill" size="lg">
        <SegmentedControlItem value="petition" label="생활민원" />
        <SegmentedControlItem value="facility" label="시설 소관" />
        {desk.hasChat && <SegmentedControlItem value="chat" label="말로 입력" />}
      </SegmentedControl>
      {isFacility && <>
        <Text type="supporting" color="secondary">보도·도로, 가로등, 신호표지, 전주·통신주, 방치 폐기물</Text>
        <SegmentedControl label="시설 확인 단계" value={desk.mode} onChange={desk.setMode} layout="fill">
          <SegmentedControlItem value="new" label="처음 신고" />
          <SegmentedControlItem value="reply" label="답변 받음" />
        </SegmentedControl>
      </>}
    </VStack>
  );
}

function Petition({desk}) {
  const {petition, setPetitionField, errors} = desk;
  return <VStack gap={3}>
    <VStack gap={1}>
      <Heading level={2}>생활민원, 있는 그대로</Heading>
      <Text type="supporting" color="secondary">가로수·공원·소음·주차·청소·도로·공사·악취 등</Text>
    </VStack>
    <TextArea ref={desk.petitionInput} label="상황" isRequired rows={4} htmlMaxLength={4000}
      description="본 일이 무엇인지 적어 주세요 · 이름·전화번호 제외"
      placeholder="예: 용두동 가로수 가지가 보행로를 가려요."
      value={petition.text} onChange={setPetitionField('text')} status={bad(errors.text)} />
    <TextInput label="주소" isOptional placeholder="예: 서울 동대문구 용두동, 가까운 건물이나 표지"
      description="정확한 주소를 몰라도 괜찮아요" maxLength={200}
      value={petition.address} onChange={setPetitionField('address')} />
    <Grid columns={{minWidth: 150}} gap={3}>
      <TextInput label="언제" isOptional placeholder="예: 오늘 아침, 매일 밤" maxLength={100}
        value={petition.occurred_at} onChange={setPetitionField('occurred_at')} />
      <TextInput label="바라는 조치" isOptional placeholder="예: 현장 확인과 가지 정비" maxLength={1000}
        value={petition.requested_action} onChange={setPetitionField('requested_action')} />
    </Grid>
    <CheckboxInput label="지금 인명 위험·화재·붕괴 등 급박한 위험이 있어요"
      description="현재 직접 확인한 위험이 있을 때만 선택"
      value={petition.immediate_danger} onChange={setPetitionField('immediate_danger')} />
    <CheckboxInput label="이 민원에 받은 답변이 있어요" value={desk.hasPetitionReply} onChange={desk.setHasPetitionReply} />
    {desk.hasPetitionReply && <Reply desk={desk} />}
  </VStack>;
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
  const isPetition = desk.mode === 'petition';
  const announce = useAnnounce();
  const quotes = sentences(reply.reply_text);
  if (reply.quote && !quotes.includes(reply.quote)) quotes.unshift(reply.quote);
  const detail = [
    reply.transferred && '이송',
    reply.channel !== '전자' && CHANNEL.find(c => c.value === reply.channel)?.label,
    !isPetition && reply.claimed_place !== '모름' && reply.claimed_place,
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
        {!isPetition && <Selector label="답변 속 도로" options={CLAIMED_ROAD} value={reply.claimed_road} onChange={setReplyField('claimed_road')} />}
      </Grid>
      <Collapsible defaultIsOpen={false}
        trigger={<Text weight="semibold">{['상세 (선택)', ...detail].join(' · ')}</Text>}>
        <VStack gap={3} paddingBlock={2}>
          <Grid columns={{minWidth: 150}} gap={3}>
            <Selector label="접수 경로" options={CHANNEL} value={reply.channel} onChange={setReplyField('channel')} />
            {!isPetition && <Selector label="답변 속 위치" options={CLAIMED_PLACE} value={reply.claimed_place}
              onChange={setReplyField('claimed_place')} />}
          </Grid>
          <CheckboxInput label="다른 기관으로 넘김(이송)" value={reply.transferred} onChange={setReplyField('transferred')} />
          {!isPetition && desk.facts.facility === '전주통신주' && <TextInput label="답변 속 표찰 회사" placeholder="언급 없으면 비움"
            maxLength={50} value={reply.claimed_owner_tag} onChange={setReplyField('claimed_owner_tag')} />}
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
            {desk.mode === 'petition' ? <Petition desk={desk} /> : <>
              {desk.mode === 'reply' && <Reply desk={desk} />}
              <Basics desk={desk} />
            </>}
            <HStack gap={2} hAlign="between">
              <Button label={desk.mode === 'petition' ? '접수 준비하기' : '결과 보기'} variant="primary" size="lg" isLoading={desk.isBusy} onClick={desk.submit} />
              <Wipe desk={desk} label="다 지우기" />
            </HStack>
          </>
        )}
      </VStack>
    </Card>
  );
}

/** 결과 한 덩어리 (처음·기다림·오류·카드) */
export function Outcome({desk, onEdit, onReturn}) {
  const {result, entry, isPair} = desk;
  if (result.kind === 'idle') {
    return (
      <Card variant="muted" padding={6}>
        <VStack gap={4}>
          <VStack gap={1}>
            <Heading level={2}>{desk.mode === 'petition' ? '불편한 일, 요청할 글로' : desk.mode === 'new' ? '첫 신고를 준비해요' : '다시 쓰기 전에, 답부터 확인해요'}</Heading>
            <Text color="secondary">{desk.mode === 'petition' ? '접수 경로와 복사할 글을 준비해요.' : '보낼 곳과 요청할 일을 함께 알려 드려요.'}</Text>
          </VStack>
          <List hasDividers>
            <ListItem startContent={<Text color="accent" weight="bold">01</Text>} label="상황과 주소 입력"
              description={<Text color="secondary">받은 답변이 있으면 원문도 붙여 넣어요.</Text>} />
            <ListItem startContent={<Text color="accent" weight="bold">02</Text>} label="다음 행동 확인"
              description={<Text color="secondary">{desk.mode === 'petition' ? '접수 경로와 더 확인할 내용을 살펴봐요.' : '기관·근거·더 확인할 내용을 살펴봐요.'}</Text>} />
            <ListItem startContent={<Text color="accent" weight="bold">03</Text>} label="글을 복사해 직접 제출"
              description={<Text color="secondary">내용을 확인한 뒤 본인이 보내요.</Text>} />
          </List>
        </VStack>
      </Card>
    );
  }
  if (result.kind === 'loading') return <VStack gap={3} hAlign="center">
    <Spinner label="확인 중" /><Text color="secondary">처음 연결할 때는 조금 걸릴 수 있어요.</Text>
    <Button label="기다림 취소" variant="ghost" onClick={desk.cancel} />
  </VStack>;
  if (result.kind === 'error') return <VStack gap={3}>
    <Banner status="error" title="확인 실패" description={result.message} />
    <HStack><Button label="다시 확인" onClick={desk.retry} /></HStack>
  </VStack>;
  return (
    <VStack gap={3}>
      {isPair
        ? (
          <VStack gap={3} data-testid="comparison-summary">
            <Heading level={2}>같은 회신, 달라지는 다음 행동</Heading>
            <Text color="secondary">아래는 가상 예시예요. 작성하던 입력은 그대로 남아 있어요.</Text>
            <Section variant="muted" padding={4}>
              <VStack gap={3}>
                <Text display="block"><Text weight="bold">같은 답변 (시청)</Text> “{NO}”</Text>
                <List hasDividers>
                  {result.items.map(({out, tag}) => {
                    const s = sections(parseCard(out.display_markdown));
                    return <ListItem key={tag} align="start" label={<Text weight="semibold">{tag} · {s.title}</Text>}
                      description={<VStack gap={1}>
                        <Text color="secondary">{s.reasons.find(r => r.startsWith('관리 기관 후보'))}</Text>
                        <Text>이 글을 보낼 곳 · <Text weight="bold">{s.to}</Text></Text>
                      </VStack>} />;
                  })}
                </List>
                <Text weight="semibold">두 경우 모두 답한 시청에 요청해요. 요청할 일이 달라요.</Text>
              </VStack>
            </Section>
            <HStack><Button label="내 입력으로 돌아가기" onClick={onReturn} /></HStack>
          </VStack>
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
        {isPair ? <Wipe desk={desk} label="새로 입력" /> : <Button label="내용 수정" onClick={onEdit} />}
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
