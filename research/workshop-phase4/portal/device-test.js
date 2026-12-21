const form=document.querySelector('#sheet');
for(const select of form.querySelectorAll('fieldset select'))for(const val of ['NOT_RUN','PASS','FAIL','BLOCKED'])select.add(new Option(val,val));
form.addEventListener('submit',event=>{
  event.preventDefault();
  const data={schema:1,testedAt:new Date().toISOString(),...Object.fromEntries(new FormData(form))};
  const ref=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)+'\n'],{type:'application/json'}));
  const link=document.createElement('a');link.href=ref;link.download='Workshop4-device-result.json';document.body.append(link);link.click();link.remove();
  setTimeout(()=>URL.revokeObjectURL(ref),3000);
  document.querySelector('#saved').textContent='保存を開始しました。ファイル名をダウンロード先で確認してください。';
});
