// 서버가 만든 카드(markdown)를 Astryx 컴포넌트로 그린다. 글자는 React가 그대로 넣으므로 회신 속 태그는 실행되지 않는다.
import {useState} from 'react';
import {Badge} from '@astryxdesign/core/Badge';
import {Banner} from '@astryxdesign/core/Banner';
import {Button} from '@astryxdesign/core/Button';
import {Card} from '@astryxdesign/core/Card';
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

function Draft({lines}) {
  const [copied, setCopied] = useState('글 복사');
  const copy = () => navigator.clipboard.writeText(lines.join('\n'))
    .then(() => setCopied('복사 완료'), () => setCopied('직접 선택'));
  return (
    <VStack gap={2}>
      <Card>
        <VStack gap={1} data-testid="draft">
          {lines.map((line, i) => <Text key={i} display="block">{line}</Text>)}
        </VStack>
      </Card>
      <HStack><Button label={copied} variant="primary" onClick={copy} /></HStack>
    </VStack>
  );
}

function Block({block, isEmergency}) {
  switch (block.type) {
    case 'title':
      return <Heading level={2}>{block.text}</Heading>;
    case 'meta':
      return (
        <HStack gap={2} wrap="wrap" vAlign="center">
          <Text type="supporting" color="secondary">보낼 곳</Text>
          <Text weight="bold">{block.to}</Text>
          <Badge label={block.confidence} variant={CONFIDENCE[block.confidence] || 'neutral'} />
        </HStack>
      );
    case 'label':
      return (
        <HStack gap={2} vAlign="center">
          <Heading level={4}>{block.text}</Heading>
          {block.note && <Text type="supporting" color="secondary">{block.note}</Text>}
        </HStack>
      );
    case 'list':
      return (
        <List density="compact" listStyle="disc">
          {block.items.map((item, i) => <ListItem key={i} label={<Text textWrap="pretty">{item}</Text>} />)}
        </List>
      );
    case 'draft':
      return <Draft lines={block.lines} />;
    case 'table': // 왕복 기록: # · 기관 · 답 · 이송 · 근거 문장. 좁은 칸에서도 읽히게 줄 목록으로 그린다
      return (
        <List density="compact" hasDividers>
          {block.rows.map(([n, agency, answer, moved, quote]) => (
            <ListItem key={n} align="start" startContent={<Text color="secondary">{n}</Text>}
              label={<Text weight="semibold">{`${agency} · ${answer} · 이송 ${moved}`}</Text>}
              description={<Text type="supporting" color="secondary" display="block">{quote}</Text>} />
          ))}
        </List>
      );
    case 'warn':
      return <Banner status="warning" title={block.text} />;
    case 'link':
      return <Link href={block.href} isExternalLink>국가법령정보센터 원문</Link>;
    case 'key':
      return (
        <VStack gap={2}>
          <Divider />
          <Text type="code" color="secondary">{block.text}</Text>
        </VStack>
      );
    default:
      return isEmergency ? <Banner status="error" title={block.text} /> : <Text display="block">{block.text}</Text>;
  }
}

export function Markdown({markdown}) {
  const blocks = parseCard(markdown);
  const isEmergency = blocks[0]?.text === '긴급 안내';
  return (
    <VStack gap={3}>
      {blocks.map((block, i) => <Block key={i} block={block} isEmergency={isEmergency} />)}
    </VStack>
  );
}

export default function ResultCard({out, tag, loadBasis}) {
  const [basis, setBasis] = useState(null);
  const [failed, setFailed] = useState('');
  const ids = [...new Set(out.result.basis || (out.result.candidates || []).map(c => c.basis))];
  return (
    <Card padding={5}>
      <VStack gap={4} data-testid="card">
        {tag && <HStack><Badge label={tag} /></HStack>}
        <Markdown markdown={out.display_markdown} />
        {basis ? <Markdown markdown={basis} /> : ids.length > 0 && (
          <HStack>
            <Button label="조문 원문" variant="ghost"
              clickAction={() => loadBasis(ids).then(o => setBasis(o.display_markdown), e => setFailed(e.message))} />
          </HStack>
        )}
        {failed && <Banner status="error" title="조회 실패" description={failed} />}
      </VStack>
    </Card>
  );
}
