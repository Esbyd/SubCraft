'''Regression tests for the ZIP restore file-input lifecycle.'''
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_PATH = os.path.join(ROOT, 'panel', 'ui.html')


class RestoreInputResetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(UI_PATH, encoding='utf-8') as f:
            source = f.read()
        start = source.index('async function restoreBackupZip(input){')
        end = source.index('\nasync function restoreHist(', start)
        cls.function = source[start:end]

    @unittest.skipUnless(shutil.which('node'), 'node not installed')
    def test_input_is_reset_on_cancel_failure_and_success(self):
        harness = r'''
const fn = FUNCTION_SOURCE;
const restore = new Function('api','confirm','toast','markDirty','load',
  fn + '; return restoreBackupZip;')(api, confirm, toast, markDirty, load);
let answer = false;
let mode = 'cancel';
function confirm(){ return answer; }
function toast(){}
function markDirty(){}
function load(){}
async function api(){
  if(mode === 'throw') throw new Error('network');
  return {json: async () => mode === 'bad'
    ? {ok:false,error:'invalid archive'} : {ok:true,files:3}};
}
async function run(m, accepted){
  mode=m; answer=accepted;
  const input={files:[{arrayBuffer:async()=>new ArrayBuffer(0)}],value:'chosen.zip'};
  await restore(input);
  if(input.value !== '') throw new Error('file input was not reset: '+m);
}
(async()=>{
  await run('cancel', false);
  await run('bad', true);
  await run('throw', true);
  await run('success', true);
  console.log('restore input reset: OK');
})().catch(e=>{console.error(e);process.exit(1)});
'''
        harness = harness.replace('FUNCTION_SOURCE', self.function)
        result = subprocess.run(
            ['node', '-e', harness], capture_output=True, text=True, timeout=10
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('restore input reset: OK', result.stdout)


if __name__ == '__main__':
    unittest.main()
