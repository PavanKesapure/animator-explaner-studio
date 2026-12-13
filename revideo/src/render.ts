import {renderVideo} from '@revideo/renderer';
async function render(){
  const file = await renderVideo({projectFile:'./src/project.ts', variables:{}, settings:{outFile:'revideo_test.mp4', workers:1, logProgress:true, puppeteer:{args:['--no-sandbox','--disable-setuid-sandbox']}}});
  console.log('RENDERED', file);
}
render();
