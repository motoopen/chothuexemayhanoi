const sharp=require("sharp"),fs=require("fs"),jobs=require("./jobs.json");
const palettes=[['#122c38','#fff3d6','#ffb63e'],['#ffefcd','#152e38','#b23919'],['#08463f','#fff4d9','#ffd470'],['#7b291d','#fff0d3','#ffc566']];
const dir=process.argv[2];
fs.mkdirSync(dir,{recursive:true});
const escape=t=>t.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
async function label(t,size,c,w=0){
 const params={text:'<span foreground="'+c+'">'+escape(t)+'</span>',font:'DejaVu Sans Bold '+size,rgba:true,dpi:72,spacing:6};
 if(w)Object.assign(params,{width:w,wrap:'word'});
 return sharp({text:params}).png().toBuffer({resolveWithObject:true})
}
const tiles=[];
async function create(index){
 const [slug,title,i,en,v]=jobs[index];
 const [bg,ink,accent]=palettes[v];
 const graphic=Buffer.from('<svg width="600" height="600" xmlns="http://www.w3.org/2000/svg"><path d="M50 85L65 49H77L83 68L96 49H108L101 85H89L94 65L80 83L74 65L63 85Z" fill="'+accent+'"/><path d="M51 501H547" stroke="'+ink+'" opacity=".48"/><circle cx="522" cy="548" r="20" fill="none" stroke="'+accent+'" stroke-width="3"/><path d="M510 548H534M524 538L534 548L524 558" fill="none" stroke="'+accent+'" stroke-width="3"/></svg>');
 let text;
 for(let size=54;size>=26;size-=2){
  text=await label(title,size,ink,502);
  if(text.info.height<=340&&text.info.width<=506)break;
 }
 if(text.info.height>340||text.info.width>506)throw Error(slug);
 tiles[i]??=await sharp(__dirname+'/tile'+i+'.webp').resize(600,600).png().toBuffer();
 const bottom=(en?'HANOI   /   FIELD GUIDE':'HÀ NỘI   /   CẨM NANG')+'     •     '+String(index+1).padStart(3,'0');
 const inputs=[{input:graphic,left:0,top:0},{input:tiles[i],left:600,top:0},{input:(await label('MOTOOPEN',25,ink)).data,left:120,top:58},{input:text.data,left:50,top:Math.round(292-text.info.height/2)},{input:(await label(bottom,20,ink)).data,left:51,top:533}];
 const canvas=sharp({create:{width:1200,height:600,channels:3,background:bg}}).composite(inputs);
 for(const quality of [86,90,94,97,99]){
 const buf=await canvas.clone().webp({quality,smartSubsample:true}).toBuffer();
 if(buf.length>300000)throw Error('oversize '+slug);
 if(buf.length>=102400){fs.writeFileSync(dir+'/'+slug+'.webp',buf);return}
 }
 throw Error('undersize '+slug)
}
(async()=>{for(let i=0;i<(+process.argv[3]||321);i+=4)await Promise.all(jobs.slice(i,i+4).map((_,j)=>create(i+j)));})().catch(e=>{console.error(e);process.exit(1)})
