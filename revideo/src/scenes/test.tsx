import {Txt, Rect, makeScene2D} from '@revideo/2d';
import {createRef, waitFor, all} from '@revideo/core';
export default makeScene2D('test', function* (view) {
  view.fill('#101828');
  const box = createRef<Rect>();
  const title = createRef<Txt>();
  view.add(<Rect ref={box} width={520} height={300} radius={36} fill={'#178a4c'} scale={0.6} opacity={0} />);
  view.add(<Txt ref={title} text={'DOCTOR DOOM'} fontSize={84} fontFamily={'Poppins'} fontWeight={800} fill={'white'} opacity={0} />);
  yield* all(box().scale(1, 0.8), box().opacity(1, 0.8), title().opacity(1, 0.8));
  yield* box().rotation(4, 0.6);
  yield* box().rotation(-4, 0.6);
  yield* waitFor(0.4);
});
