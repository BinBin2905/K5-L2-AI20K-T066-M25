const launch=document.querySelector('.launch')
if(window.M25_FRONTEND) launch.href=new URL('/benchmark',window.M25_FRONTEND).href
else {
 launch.textContent='Duyệt ảnh mẫu'
 launch.href='#review'
 launch.onclick=()=>{$('review').open=true}
}
const $=id=>document.getElementById(id)
const ids=[31,16,7], classes={person:0,bicycle:1,car:2,motorcycle:3,bus:5,truck:7,'traffic light':9}
const excluded=new Set()
let current=31, visible=true, rows=[]
function draw(animate=false){
 const limit=$('threshold').value/100
 const candidates=predictions[current].filter(r=>r[1]>=limit)
 rows=candidates.filter(row=>!excluded.has(row))
 $('choices').replaceChildren(...candidates.map((row,index)=>{
   const b=document.createElement('button')
   b.textContent=(index+1)+' · '+row[0]+' '+Math.round(row[1]*100)+'%'
   b.setAttribute('aria-pressed',String(!excluded.has(row)))
   b.onclick=()=>{
     if(excluded.has(row))excluded.delete(row)
     else excluded.add(row)
     draw()
     $('choices').children[index].focus({preventScroll:true})
   }
   return b
 }))
 $('restore').disabled=!predictions[current].some(row=>excluded.has(row))
 $('score').textContent=limit.toFixed(2).replace('.',',')
 $('count').textContent=rows.length+' khung'
 $('toggle').textContent=visible?'Ẩn nhãn':'Hiện nhãn'
 $('toggle').setAttribute('aria-pressed',visible)
 const used=[]
 $('boxes').innerHTML=visible?rows.map(([name,s,x,y,a,b],i)=>{
 const label=x<1160&&!used.some(([l,t])=>Math.abs(l-x)<170&&Math.abs(t-y)<55)
 if(label)used.push([x,y])
 return `<div class="box" style="left:${x/12.8}%;top:${y/7.2}%;width:${(a-x)/12.8}%;height:${(b-y)/7.2}%;--c:${name==='car'?'#c3fb70':'#65eaff'};--delay:${animate?i*.08:0}s;${animate?'':'animation:none'}">${label?'<b>'+name+' '+Math.round(s*100)+'%</b>':''}</div>`
 }).join(''):''
}
function choose(id){
 current=id
 $('photo').src=id+'.jpg'
 for(const b of $('thumbs').children)b.setAttribute('aria-pressed',b.dataset.id==id)
 visible=true
 draw(true)
}
ids.forEach((id,i)=>{
 const b=document.createElement('button')
 b.dataset.id=id
 b.innerHTML=`<img src="${id}.jpg" alt="Ảnh đường phố ${i+1}">`
 b.onclick=()=>choose(id)
 $('thumbs').append(b)
})
$('threshold').oninput=()=>draw()
$('toggle').onclick=()=>{visible=!visible;draw(visible)}
$('download').onclick=()=>{
 const text=rows.map(([name,,x,y,a,b])=>[classes[name],(x+a)/2560,(y+b)/1440,(a-x)/1280,(b-y)/720].join(' ')).join('\n')
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([text],{type:'text/plain'}))
 a.download='m25-'+current+'.txt'
 a.click()
 setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
$('restore').onclick=()=>{
 for(const row of predictions[current])excluded.delete(row)
 draw()
}
choose(31)
const steps=[
 ['Liên kết dữ liệu','Tải ảnh vào Library. Nếu đã có nhãn chuẩn, liên kết chúng với đúng bộ ảnh để đánh giá mô hình.','Library',[['Ảnh','images.zip'],['Nhãn chuẩn','gt.zip'],['Định dạng','YOLO']]],
 ['Ghép đúng lớp','Một người có thể mang ID 0 trong mô hình nhưng ID 4 trong bộ nhãn. M25 tự ghép tên trùng và để bạn xác nhận phần còn lại.','Benchmark · Ghép lớp',[['Mô hình','Nhãn chuẩn'],['0 · person','4 · person'],['1 · bicycle','0 · bike']]],
 ['Duyệt và sửa khung','Trong Workspace, di chuyển, đổi kích thước hoặc xóa khung sai. Tải nhãn YOLO sau khi duyệt.','Workspace · Xem dự đoán'],
 ['So sánh mô hình','Chạy hai mô hình trên cùng bộ ảnh. Dùng precision và recall để cân nhắc giữa báo nhầm và bỏ sót. Xuất CSV để chia sẻ kết quả.','Reports · YOLO26x / 5.000 ảnh',[['Precision','79,73%'],['Recall','48,98%'],['mAP 50–95','25,54%']]]
]
function show(i){
 Array.from($('steps').children).forEach((b,j)=>{b.setAttribute('aria-pressed',i===j);b.lastElementChild.hidden=i!==j})
 const [,,title,lines]=steps[i]
 $('example').innerHTML=`<div class="card"><b>${title}</b>${lines?lines.map(([k,v])=>`<div class="row"><span>${k}</span><b>${v}</b></div>`).join(''):'<div class="scene"><img src="16.jpg" alt="Hai xe tải"><div class="box" style="left:38%;top:47.36%;height:40.7%;width:27.65%;--c:#65eaff"><b>truck 96%</b></div></div>'}</div>`
}
steps.forEach(([title,desc],i)=>{
 const b=document.createElement('button')
 b.className='step'
 b.innerHTML=`<span>0${i+1}</span><b>${title}</b><p>${desc}</p>`
 b.onclick=()=>show(i)
 $('steps').append(b)
})
show(0)
const modal=document.querySelector('dialog'),video=document.querySelector('video')
$('play').onclick=()=>{modal.showModal();video.play()}
$('close').onclick=()=>modal.close()
modal.onclose=()=>video.pause()
