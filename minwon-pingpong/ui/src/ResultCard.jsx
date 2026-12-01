// 서버가 만든 카드(markdown)를 Astryx 컴포넌트로 그린다. 글자는 React가 그대로 넣으므로 회신 속 태그는 실행되지 않는다.
// 순서: 다음 행동 → 복사할 글 → 주의 → 근거·기록·조건(접는 목록)
import {useState} from 'react';
import {Badge} from '@astryxdesign/core/Badge';
import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {Card} from '@astryxdesign/core/Card';
import {Collapsible, CollapsibleGroup} from '@astryxdesign/core/Collapsible';
import {Divider} from '@astryxdesign/core/Divider';
import {Heading} from '@astryxdesign/core/Heading';
import {HStack, VStack} from '@astryxdesign/core/Layout';
import {Link} from '@astryxdesign/core/Link';
import {List, ListItem} from '@astryxdesign/core/List';
import {Text} from '@astryxdesign/core/Text';

const LAW = 'https://www.law.go.kr/';
const CONFIDENCE = {'확정': 'success', '유력': 'info', '확인 필요': 'warning', '긴급': 'error'};

/** 카드의 줄 머리(##, **, -, >, |, ⚠️, `)로 블록을 나눈다. render.py의 형식과 함께 바꾼다. */
export function parseCard(markdown) {
  const lines = markdown.split('\n'), blocks = [];
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const take = prefix => {
      const got = [];
      while (i < lines.length && lines[i].startsWith(prefix)) got.push(lines[i++]);
      i--;
      return got;
    };
    const meta = line.match(/^\*\*보낼 곳:\*\* (.*) · \*\*확신:\*\* (.*)$/);
    const label = line.match(/^\*\*([^*]+)\*\*( \(.*\))?$/);
    if (line.startsWith('## ')) blocks.push({type: 'title', text: line.slice(3)});
    else if (meta) blocks.push({type: 'meta', to: meta[1], confidence: meta[2]});
    else if (label) blocks.push({type: 'label', text: label[1], note: (label[2] || '').trim().slice(1, -1)});
    else if (line.startsWith('> ')) blocks.push({type: 'draft', lines: take('> ').map(x => x.slice(2))});
    else if (line.startsWith('|')) {
      const rows = take('|').filter(x => !/^\|[-| ]+\|$/.test(x)).map(x => x.slice(1, -1).split('|').map(c => c.trim()));
      blocks.push({type: 'table', head: rows[0], rows: rows.slice(1)});
    } else if (line.startsWith('- ')) blocks.push({type: 'list', items: take('- ').map(x => x.slice(2))});
    else if (line.startsWith('⚠️ ')) blocks.push({type: 'warn', text: line.slice(3)});
    else if (line.startsWith('`')) blocks.push({type: 'key', text: line.replaceAll('`', '')});
    else if (line.startsWith(LAW)) blocks.push({type: 'link', href: line});
    else if (line.trim()) blocks.push({type: 'text', text: line.replaceAll('**', '')});
  }
  return blocks;
}

/** 블록 → 판정 카드의 칸 */
export function sections(blocks) {
  const s = {reasons: [], warns: [], asks: [], laws: [], rows: [], flips: [], note: ''};
  let under = '';
  for (const b of blocks) {
    if (b.type === 'title') s.title = b.text;
    else if (b.type === 'meta') Object.assign(s, {to: b.to, confidence: b.confidence});
    else if (b.type === 'label') {
      under = b.text;
      if (under === '왕복 기록') s.note = b.note;
    } else if (b.type === 'list') ({'근거 조문': s.laws, '추가 정보': s.asks, '결론이 바뀌는 조건': s.flips}[under] || s.reasons).push(...b.items);
    else if (b.type === 'text') s.reasons.push(b.text);
    else if (b.type === 'table') s.rows = b.rows;
    else if (b.type === 'draft') s.draft = b.lines;
    else if (b.type === 'warn') s.warns.push(b.text);
    else if (b.type === 'key') s.key = b.text;
  }
  return s;
}

/** 화면 읽기 프로그램에 알릴 한 줄 */
export function spoken({out, tag}) {
  if (out.reply) return `AI 질문. ${out.reply}`;
  const {title, to} = sections(parseCard(out.display_markdown));
  return [tag, title, to && `보낼 곳 ${to}`].filter(Boolean).join(', ');
}

function Lines({items}) {
  return (
    <List density="compact" listStyle="disc">
      {items.map((item, i) => <ListItem key={i} label={<Text textWrap="pretty">{item}</Text>} />)}
    </List>
  );
}

// 왕복 기록: # · 기관 · 답 · 이송 · 근거 문장. 좁은 칸에서도 읽히게 줄 목록으로 그린다
function Rows({rows}) {
  return (
    <List density="compact" hasDividers>
      {rows.map(([n, agency, answer, moved, quote]) => (
        <ListItem key={n} align="start" startContent={<Text color="secondary">{n}</Text>}
          label={<Text weight="semibold">{`${agency} · ${answer} · 이송 ${moved}`}</Text>}
          description={<Text type="supporting" color="secondary" display="block">{quote}</Text>} />
      ))}
    </List>
  );
}

function Draft({lines, tag}) {
  const [copied, setCopied] = useState('글 복사');
  // http 주소처럼 clipboard가 없는 곳에서도 안내가 뜨게 한다
  const copy = () => Promise.resolve().then(() => navigator.clipboard.writeText(lines.join('\n')))
    .then(() => setCopied('복사 완료'), () => setCopied('직접 선택'));
  return (
    <VStack gap={2} role="group" aria-label="복사할 글">
      <HStack gap={2} hAlign="between" vAlign="center">
        <VStack gap={0}>
          <Heading level={3}>복사할 글</Heading>
          <Text type="supporting" color="secondary">확인 후 직접 제출</Text>
        </VStack>
        {/* 비교 화면의 두 버튼은 이름으로 구분된다 */}
        <Button label={tag ? `${tag} ${copied}` : copied} variant="primary" size="lg" onClick={copy}>{copied}</Button>
      </HStack>
      <Card>
        <VStack gap={1} data-testid="draft">
          {lines.map((line, i) => <Text key={i} display="block">{line}</Text>)}
        </VStack>
      </Card>
    </VStack>
  );
}

function Details({s}) {
  const parts = [
    s.laws.length > 0 && {id: 'laws', label: `근거 조문 ${s.laws.length}`, body: <Lines items={s.laws} />},
    s.rows.length > 0 && {id: 'rows', label: `왕복 기록 ${s.rows.length} · ${s.note}`, body: <Rows rows={s.rows} />},
    s.flips.length > 0 && {id: 'flips', label: '결론이 바뀌는 조건', body: <Lines items={s.flips} />},
  ].filter(Boolean);
  if (!parts.length) return null;
  return (
    <CollapsibleGroup type="multiple" defaultValue={['laws']} hasDividers>
      {parts.map(p => (
        <Collapsible key={p.id} value={p.id} trigger={<Text weight="semibold">{p.label}</Text>}>{p.body}</Collapsible>
      ))}
    </CollapsibleGroup>
  );
}

/** get_basis 카드처럼 판정이 아닌 글을 위에서부터 그대로 그린다 */
export function Markdown({markdown}) {
  return (
    <VStack gap={3}>
      {parseCard(markdown).map((b, i) => {
        if (b.type === 'title') return <Heading key={i} level={2}>{b.text}</Heading>;
        if (b.type === 'label') return <Heading key={i} level={4}>{b.text}</Heading>;
        if (b.type === 'link') return <Link key={i} href={b.href} isExternalLink>국가법령정보센터 원문</Link>;
        if (b.type === 'list') return <Lines key={i} items={b.items} />;
        return <Text key={i} display="block">{b.text}</Text>;
      })}
    </VStack>
  );
}

export default function ResultCard({out, tag, onEdit, loadBasis}) {
  const [basis, setBasis] = useState(null);
  const [isOpen, setOpen] = useState(false);
  const [failed, setFailed] = useState('');
  const s = sections(parseCard(out.display_markdown));
  const ids = [...new Set(out.result.basis || (out.result.candidates || []).map(c => c.basis))];
  const isEmergency = s.title === '긴급 안내';
  const key = <Text type="code" color="secondary">{s.key}</Text>;
  // 같은 버튼으로 열고 닫는다. 버튼이 사라지면 키보드 위치를 잃는다
  const toggle = () => {
    if (basis) return setOpen(!isOpen);
    setFailed('');
    return loadBasis(ids).then(o => { setBasis(o.display_markdown); setOpen(true); }, e => setFailed(e.message));
  };
  return (
    <Card padding={5}>
      <VStack gap={4} data-testid="card">
        {tag && (
          <HStack gap={2} wrap="wrap" vAlign="center">
            <Badge label={tag} />
            {/* 비교에서는 재현키만 짧게 위에 둔다 */}
            <Text type="code" color="secondary">{s.key.split(' · ').at(-1)}</Text>
          </HStack>
        )}
        <VStack gap={2}>
          <Heading level={2}>{s.title}</Heading>
          <HStack gap={2} wrap="wrap" vAlign="center">
            <Text type="supporting" color="secondary">보낼 곳</Text>
            <Text type="large" weight="bold">{s.to}</Text>
            <Badge label={s.confidence} variant={CONFIDENCE[s.confidence] || 'neutral'} />
          </HStack>
          {isEmergency
            ? s.reasons.map((r, i) => <Banner key={i} status="error" title={r} />)
            : (
              <VStack gap={0.5}>
                {s.reasons.map((r, i) => {
                  // 면·동에 따라 갈리는 줄은 또렷하게
                  const isKey = r.startsWith('관리 기관 후보');
                  return (
                    <Text key={i} display="block" weight={isKey ? 'semibold' : undefined}
                      color={isKey ? 'primary' : 'secondary'}>{r}</Text>
                  );
                })}
              </VStack>
            )}
        </VStack>
        {s.asks.length > 0 && (
          <VStack gap={1}>
            <Heading level={3}>추가 정보</Heading>
            <Lines items={s.asks} />
            {onEdit && <HStack><Button label="입력하러 가기" onClick={onEdit} /></HStack>}
          </VStack>
        )}
        {s.draft && <Draft lines={s.draft} tag={tag} />}
        {s.warns.length > 0 && (
          <VStack gap={2} role="group" aria-label="주의">
            {s.warns.map((w, i) => <Banner key={i} status="warning" title={w} />)}
          </VStack>
        )}
        <Details s={s} />
        {isOpen && <Markdown markdown={basis} />}
        <Divider />
        <HStack gap={2} hAlign="between" vAlign="center" wrap="wrap">
          {tag ? <span /> : key}
          {ids.length > 0 && <Button label={isOpen ? '조문 닫기' : '조문 원문'} variant="ghost" clickAction={toggle} />}
        </HStack>
        {failed && <Banner status="error" title="조회 실패" description={failed} />}
      </VStack>
    </Card>
  );
}
