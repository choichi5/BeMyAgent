// 넓으면 왼쪽 입력·오른쪽 결과, 좁으면 위아래. 면·동 비교는 결과만 넓게
import {useEffect, useRef} from 'react';
import {Grid} from '@astryxdesign/core/Grid';
import {useAnnounce} from '@astryxdesign/core/hooks';
import {VStack} from '@astryxdesign/core/Layout';

import {spoken} from './ResultCard.jsx';
import {useDesk} from './desk.js';
import {DemoBar, Footer, InputCard, Outcome, Page, Title, useReveal} from './parts.jsx';

export default function App() {
  const desk = useDesk();
  const {result, isPair} = desk;
  const form = useRef(null);
  const out = useReveal(result);
  const announce = useAnnounce();

  // 화면 읽기 프로그램에는 카드 전체 대신 결론만 알린다
  useEffect(() => {
    if (result.kind === 'error') announce(`확인 실패. ${result.message}`, 'assertive');
    if (result.kind === 'cards') announce(`결과: ${result.items.map(spoken).join('. ')}`);
  }, [result]);

  const focusForm = () => {
    form.current.scrollIntoView();
    form.current.querySelector(desk.mode === 'chat' ? 'textarea' : '[role=radio][aria-checked=true]')?.focus({preventScroll: true});
  };
  const edit = () => {
    if (desk.mode === 'chat') desk.setMode(desk.filled);
    requestAnimationFrame(focusForm);
  };
  const returnToInput = () => {
    desk.returnToInput();
    requestAnimationFrame(focusForm);
  };

  return (
    <Page width={1160}>
      <Title />
      <DemoBar desk={desk} />
      {/* 비교할 때 입력 칸은 감추기만 한다. 지웠다 새로 만들면 키보드 위치와 접은 상태를 잃는다 */}
      <Grid columns={isPair ? 1 : {minWidth: 420, max: 2}} gap={4} align="start">
        <VStack ref={form} style={isPair ? {display: 'none'} : undefined}><InputCard desk={desk} /></VStack>
        <VStack ref={out} data-testid="out"><Outcome desk={desk} onEdit={edit} onReturn={returnToInput} /></VStack>
      </Grid>
      <Footer />
    </Page>
  );
}
