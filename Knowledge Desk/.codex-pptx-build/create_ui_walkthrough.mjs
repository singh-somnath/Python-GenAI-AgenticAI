import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const runtimeRoot = 'C:/Users/somnath.singh/.cache/codex-runtimes/codex-primary-runtime';
process.env.RUNTIME_NODE_MODULES = path.join(runtimeRoot, 'dependencies/node/node_modules');
const { Presentation, PresentationFile } = await import(pathToFileURL(path.join(runtimeRoot, 'dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs')).href);
const SKILL = 'C:/Users/somnath.singh/.codex/plugins/cache/openai-primary-runtime/presentations/26.1210.11222/skills/presentations/container_tools';
const { finalizePresentation } = await import(pathToFileURL(path.join(SKILL, 'artifact_tool_utils.mjs')).href);

const ROOT = process.cwd();
const BUILD = path.join(ROOT, '.codex-pptx-build');
const OUTPUT = path.join(ROOT, 'deliverables');
const FINAL = path.join(OUTPUT, 'Enterprise_Knowledge_Assistant_Advanced_RAG_Submission_Final.pptx');
const DRAFT = path.join(BUILD, 'ui-walkthrough-candidate.pptx');
const W = 1280, H = 720, FONT = 'Arial';
const C = { navy:'#102637', navy2:'#193A4C', teal:'#287F7B', tealLight:'#DCEBE7', coral:'#DF765D', ink:'#1B2D38', muted:'#586B75', paper:'#F5F3ED', white:'#FFFFFF', line:'#D7DDD9', soft:'#EAEDE8', cream:'#F2E8D8' };
const deck = Presentation.create({ slideSize: { width: W, height: H } });

function shape(slide, x, y, w, h, fill, opts={}) {
  return slide.shapes.add({ geometry:opts.geometry||'rect', name:opts.name||'shape', position:{left:x,top:y,width:w,height:h}, fill,
    line:{style:'solid',fill:opts.stroke||'none',width:opts.stroke?(opts.strokeWidth||1):0}, ...(opts.radius?{borderRadius:opts.radius}:{}) });
}
function txt(slide, value, x, y, w, h, size, color=C.ink, opts={}) {
  const box=slide.shapes.add({geometry:'textbox',name:opts.name||'text',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
  box.text=value; box.text.style={typeface:FONT,fontSize:`${size}pt`,color,bold:Boolean(opts.bold),alignment:opts.align||'left',verticalAlignment:opts.valign||'top',wrap:'square',autoFit:'shrinkText',insets:0}; return box;
}
function line(slide,x,y,w,color=C.line,h=1){shape(slide,x,y,w,h,color);}
function header(slide, kicker, title, subtitle, page) {
  slide.background.fill=C.paper;
  txt(slide,kicker.toUpperCase(),76,40,760,22,10.5,C.teal,{bold:true,name:'Section label'});
  txt(slide,title,76,76,1128,60,30,C.navy,{bold:true,name:'Title'});
  txt(slide,subtitle.replace(/[.!?]\s*$/,''),78,143,1085,54,16,C.muted,{name:'Subtitle'});
  line(slide,78,674,1124,C.line,1);
  txt(slide,'KNOWLEDGE DESK  •  UI WALKTHROUGH',78,684,650,17,9,C.muted,{name:'Footer'});
  txt(slide,String(page).padStart(2,'0'),1150,681,48,20,10,C.teal,{bold:true,align:'right',name:'Page'});
}
function notes(slide, cues, sources=[]) {
  const p=[]; if(cues.length)p.push('Notes\n'+cues.map(s=>`• ${s}`).join('\n')); if(sources.length)p.push('Sources\n'+sources.map(s=>`• ${s}`).join('\n')); slide.speakerNotes.text=p.join('\n\n');
}
function screenshotFrame(slide, title, recommended, x=78, y=236, w=668, h=372) {
  txt(slide,title.toUpperCase(),x,y-27,w,19,9.5,C.teal,{bold:true});
  shape(slide,x,y,w,h,'#ECEEE9',{stroke:'#9BAEAA',strokeWidth:2,radius:'rounded-lg',name:'Screenshot placeholder'});
  shape(slide,x+16,y+16,w-32,h-32,'none',{stroke:'#BEC9C5',strokeWidth:1,radius:'rounded-md',name:'Screenshot inner frame'});
  txt(slide,'ADD UI SCREENSHOT HERE',x+65,y+127,w-130,30,15,C.navy,{bold:true,align:'center',name:'Screenshot instruction'});
  txt(slide,recommended,x+72,y+168,w-144,92,12,C.muted,{align:'center',valign:'middle',name:'Screenshot details'});
}
function sidebar(slide, label, title, bullets, x=792, y=250, w=390) {
  txt(slide,label.toUpperCase(),x,y,w,20,10,C.coral,{bold:true});
  txt(slide,title,x,y+34,w,53,19,C.navy,{bold:true});
  bullets.forEach((b,i)=>{
    const yy=y+111+i*72;
    shape(slide,x,yy+2,18,18,C.teal,{geometry:'ellipse'});
    txt(slide,b,x+32,yy-2,w-32,56,13,C.ink);
  });
}
function stepBox(slide,x,y,w,h,num,title,body,fill=C.white) {
  shape(slide,x,y,w,h,fill,{stroke:fill===C.white?C.line:undefined,radius:'rounded-lg',name:`Step ${num}`});
  shape(slide,x+16,y+15,31,31,C.teal,{geometry:'ellipse'});
  txt(slide,String(num),x+16,y+20,31,20,11,C.white,{bold:true,align:'center'});
  txt(slide,title,x+57,y+17,w-72,38,15,C.navy,{bold:true});
  txt(slide,body,x+18,y+65,w-36,h-76,12,C.muted);
}

// 1. Cover identifies the project, author, and topics for written submission.
{
  const s=deck.slides.add(); s.background.fill=C.navy;
  const bytes=await fs.readFile(path.join(BUILD,'cover.png'));
  s.images.add({blob:bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),contentType:'image/png',alt:'Illustration of documents flowing through search into an answer',fit:'cover',position:{left:0,top:0,width:W,height:H}});
  shape(s,0,0,465,H,C.navy,{name:'Cover text panel'}); shape(s,76,69,56,5,C.coral);
  txt(s,'PROJECT SUBMISSION',76,97,360,25,10.5,'#B9D5D0',{bold:true});
  txt(s,'Enterprise\nKnowledge Assistant\nwith Advanced RAG',76,150,375,153,29,C.white,{bold:true,name:'Cover title'});
  txt(s,'Project overview: React interface and advanced RAG workflow',78,323,340,86,15,'#E4E9E7');
  txt(s,'SUBMITTED BY',78,455,220,17,9,'#B9D5D0',{bold:true});
  txt(s,'Somnath Singh',78,480,310,28,16,C.white,{bold:true});
  txt(s,'IIT Patna  •  USDC GenAI Development Program',78,515,350,36,10.5,'#D1DEDA');
  shape(s,0,600,W,120,C.navy,{name:'Main topics band'});
  txt(s,'MAIN TOPICS',78,612,230,17,9,'#A9CECA',{bold:true});
  txt(s,'React UI  •  Local ingestion  •  Embeddings + FAISS  •  Semantic + BM25 retrieval',78,638,1124,22,10.5,C.white,{bold:true});
  txt(s,'Reranking  •  Conversation memory  •  Citations  •  Grounded answers  •  Privacy',78,670,1124,22,10.5,'#DCEBE7');
  notes(s,['The cover art is a generated illustration. This document describes the React user interface and the RAG workflow.'],['IIT Patna USDC GenAI Development Program Final Evaluation requirements.']);
}

// 2. UI tour: start and ask. The user can drop in a real screenshot later.
{
  const s=deck.slides.add(); header(s,'React user interface  •  1 of 3','Ask a question in the React interface','The React frontend starts a chat request and displays the conversation as the local API prepares an answer.',2);
  screenshotFrame(s,'Suggested image: React chat screen','Add a screenshot of the React app with the conversation list, selected chat, and question box visible. Keep private document names and personal data out of the image.');
  sidebar(s,'How it works','From question to request',[ 'The user selects a saved conversation or starts a new one.', 'The question is entered and submitted in the chat window.', 'The browser sends the question and recent turns to the local API.' ]);
  notes(s,['Replace the placeholder with a screenshot of the running UI. If the app is not running, start the API and Vite frontend locally before capture. Do not include secrets or private source text.'],['Current implementation: frontend/src/App.tsx, frontend/src/components/, and api/app.py.']);
}

// 3. UI tour: read an answer and inspect the sources.
{
  const s=deck.slides.add(); header(s,'React user interface  •  2 of 3','Review an answer and its source','Numbered references connect an answer to source details displayed in the React interface.',3);
  screenshotFrame(s,'Suggested image: answer with sources','Add a completed answer showing an inline citation and its matching source entry with file and page details. Use an approved, non-sensitive document.');
  sidebar(s,'How it helps','Follow the citation',[ 'Citation numbers make source references easy to spot.', 'Each number matches an item in the source list.', 'File and page details help readers locate the relevant passage.' ]);
  shape(s,792,590,390,55,C.cream,{radius:'rounded-md'});
  txt(s,'Source numbers make it easier to trace an answer to a file and page for review.',808,601,360,34,11.5,C.navy,{bold:true,valign:'middle'});
  notes(s,['Use a screenshot after confirming the displayed answer and source details match. The numbered source list makes it easier to review where an answer drew its information.'],['Current implementation: backend/llmResponse.py and backend/rag_service.py.']);
}

// 4. UI tour: follow-up, saved history, reset, and errors.
{
  const s=deck.slides.add(); header(s,'React user interface  •  3 of 3','Continue, revisit, or reset a conversation','Browser-saved conversations make follow-up questions and earlier chats easy to manage.',4);
  screenshotFrame(s,'Suggested image: conversation history','Add a screenshot showing a follow-up answer and the conversation list. A second image can show reset or a sample request error.');
  sidebar(s,'How it helps','Keep conversations organized',[ 'Recent turns help the app understand follow-up questions.', 'Saved conversations let users return to earlier chats.', 'Reset clears the selected chat; error feedback helps users recognize a failed request.' ]);
  shape(s,792,590,390,55,C.tealLight,{radius:'rounded-md'});
  txt(s,'Browser-saved chats make it easy to return to an earlier conversation.',808,601,360,35,11.5,C.navy,{bold:true,valign:'middle'});
  notes(s,['Reset clears the selected browser-saved conversation and its context. Recent turns are sent with each request so the app can handle follow-up questions.'],['Current implementation: frontend/src/services/conversationStore.ts, frontend/src/App.tsx, and api/app.py.']);
}

// 5. Ingestion: first step behind the UI.
{
  const s=deck.slides.add(); header(s,'Behind the answer  •  1 of 4','Local documents become searchable passages','Before a question is asked, the app prepares supported documents and keeps source details with each passage.',5);
  const xs=[78,365,652,939];
  const rows=[['Local folder','PDF and TXT are read from the configured folder.'],['Clean and chunk','Text is normalized and split into overlapping passages.'],['Create embeddings','OpenAI represents each passage as a numeric vector.'],['Save locally','FAISS stores the vector index; a fingerprint detects corpus changes.']];
  rows.forEach((r,i)=>stepBox(s,xs[i],282,248,190,i+1,r[0],r[1],i===2?C.tealLight:C.white));
  [334,621,908].forEach(x=>shape(s,x,374,25,3,C.coral));
  line(s,80,518,1120,C.line,1);
  txt(s,'Each passage carries a file name, a PDF page when available, and a chunk ID.',82,548,1070,34,15,C.navy,{bold:true});
  notes(s,['The original documents and FAISS index remain local. Document text is sent to OpenAI for embeddings, so only approved documents should be used.'],['Current implementation: backend/loader.py and backend/retriever_faiss.py.','IIT Patna USDC GenAI Development Program Final Evaluation requirements.']);
}

// 6. Retrieval: semantic plus keyword, then local reranking.
{
  const s=deck.slides.add(); header(s,'Behind the answer  •  2 of 4','Find and rank passages for the question','Meaning search and keyword search work together; a local cross-encoder then reorders their candidate passages.',6);
  stepBox(s,82,270,326,142,1,'Vector search','Finds passages with related meaning, even if wording differs.',C.tealLight);
  stepBox(s,82,445,326,142,2,'BM25 keyword search','Finds passages that share important terms.',C.white);
  shape(s,447,337,82,3,C.coral); shape(s,447,512,82,3,C.coral); shape(s,526,337,3,176,C.coral); shape(s,527,424,70,3,C.coral);
  stepBox(s,594,340,280,168,3,'Combine rankings','Reciprocal-rank fusion blends the two result lists.',C.navy);
  // Override text colors on the dark fusion step for clear contrast.
  const fusion=s.shapes.items.slice(-2);
  for (const item of fusion) { if(item.text) item.text.style={typeface:FONT,fontSize:'12pt',color:C.white,wrap:'square',autoFit:'shrinkText',insets:0}; }
  shape(s,889,424,70,3,C.coral);
  stepBox(s,965,340,240,168,4,'Rerank locally','The cross-encoder compares question and passage, then forwards full top chunks.',C.white);
  txt(s,'Why it helps: focused, high-ranking passages give answer generation useful context.',84,615,1080,25,12,C.muted,{bold:true});
  notes(s,['Vector and keyword search bring complementary matches together. The local cross-encoder puts the strongest candidates first so answer generation receives focused context.'],['Current implementation: backend/retriever_bm25.py and backend/hybrid_retriever.py.','IIT Patna USDC GenAI Development Program Final Evaluation requirements.']);
}

// 7. Memory and answer generation.
{
  const s=deck.slides.add(); header(s,'Behind the answer  •  3 of 4','Recent turns help the app understand a follow-up','The app can rewrite a follow-up for retrieval, while the original question is used to generate the answer from retrieved context.',7);
  const xx=[82,365,648,931];
  const arr=[['Recent browser turns','A bounded history is sent with this request.'],['Rewrite for search','Resolve references such as “it” or “that policy”.'],['Retrieve context','Search finds passages for the clarified question.'],['Generate answer','The original question and context go to the answer model.']];
  arr.forEach((a,i)=>{
    shape(s,xx[i],295,250,188,i===3?C.navy:(i===1?C.tealLight:C.white),{stroke:i===0||i===2?C.line:undefined,radius:'rounded-lg'});
    txt(s,String(i+1).padStart(2,'0'),xx[i]+18,315,46,24,11,i===3?'#A9CECA':C.teal,{bold:true});
    txt(s,a[0],xx[i]+18,354,214,52,16,i===3?C.white:C.navy,{bold:true});
    txt(s,a[1],xx[i]+18,415,214,54,12,i===3?'#DFE8E5':C.muted);
    if(i<3)shape(s,xx[i]+255,386,24,3,C.coral);
  });
  shape(s,82,533,1105,64,C.cream,{radius:'rounded-md'});
  txt(s,'How it helps: recent context lets users ask natural follow-up questions without repeating earlier details.',104,550,1060,31,12.5,C.navy,{bold:true,valign:'middle'});
  notes(s,['The browser saves conversations in localStorage and sends recent turns with each question. This gives the answer flow context for follow-up questions while keeping the saved chat easy to revisit in the browser.'],['Current implementation: backend/llmResponse.py, api/app.py, frontend/src/App.tsx, and frontend/src/services/conversationStore.ts.']);
}

// 8. Citations and missing-evidence behavior.
{
  const s=deck.slides.add(); header(s,'Behind the answer  •  4 of 4','Show sources and handle missing information','Grounded-answer instructions guide the model; numbered citations connect the response to retrieved passages.',8);
  stepBox(s,82,280,330,170,1,'Answer cites [S1]','The model refers to one of the retrieved passages.',C.navy);
  // Dark source box contrast.
  for(const item of s.shapes.items.slice(-2)){ if(item.text)item.text.style={typeface:FONT,fontSize:'12pt',color:C.white,wrap:'square',autoFit:'shrinkText',insets:0}; }
  shape(s,435,362,90,3,C.coral);
  stepBox(s,536,280,330,170,2,'Service checks the ID','Unknown IDs are removed; known IDs become [1] with file and page details.',C.tealLight);
  shape(s,889,362,82,3,C.coral);
  stepBox(s,982,280,220,170,3,'UI shows sources','The user can connect the answer to returned references.',C.white);
  shape(s,82,501,535,110,C.cream,{radius:'rounded-md'});
  txt(s,'No matching passage',104,522,470,24,15,C.navy,{bold:true});
  txt(s,'The user gets a clear “not found” response when search returns nothing.',104,560,475,30,12.5,C.muted);
  shape(s,646,501,556,110,C.white,{stroke:C.line,radius:'rounded-md'});
  txt(s,'Why citations help',668,522,480,24,15,C.teal,{bold:true});
  txt(s,'Readers can review the linked file and page to understand the answer’s source.',668,560,500,32,12.5,C.muted);
  notes(s,['Answer instructions ask the model to stay grounded in retrieved context. When search returns no passages, the service responds “not found.” Numbered references give the user a clear path to review source details.'],['Current implementation: backend/llmResponse.py and backend/rag_service.py.','IIT Patna USDC GenAI Development Program Final Evaluation requirements.']);
}

// 9. Privacy and intended local operating model.
{
  const s=deck.slides.add(); header(s,'Privacy and intended use','Local documents with a clear processing path','Documents and FAISS stay on the machine; selected text goes to OpenAI for embeddings and answers.',9);
  txt(s,'LOCAL',82,247,475,22,10,C.teal,{bold:true}); line(s,82,280,490,C.teal,3);
  ['Original PDF and TXT files','FAISS search index','Saved conversations in this browser'].forEach((v,i)=>{shape(s,83,315+i*62,17,17,C.teal,{geometry:'ellipse'});txt(s,v,116,311+i*62,438,28,14,C.ink);});
  txt(s,'SENT TO OPENAI',663,247,475,22,10,C.coral,{bold:true}); line(s,663,280,490,C.coral,3);
  ['Document text for embeddings','Question and retrieved passages','Recent conversation context for rewriting and answering'].forEach((v,i)=>{shape(s,664,315+i*62,17,17,C.coral,{geometry:'ellipse'});txt(s,v,697,311+i*62,445,39,14,C.ink);});
  shape(s,82,530,1070,76,C.navy,{radius:'rounded-md'});
  txt(s,'Single-user local setup  •  API runs on localhost  •  Conversations are saved in this browser',104,548,1025,28,13,C.white,{bold:true,valign:'middle'});
  notes(s,['The localhost setup fits the project’s single-user local workflow. The React browser stores conversations so users can return to their history.'],['Current project guidance in AGENTS.md: privacy and local operating model.']);
}

// 10. Thank-you close.
{
  const s=deck.slides.add(); s.background.fill=C.navy;
  shape(s,0,0,16,H,C.coral); txt(s,'KNOWLEDGE DESK',78,86,500,24,11,'#B9D5D0',{bold:true});
  txt(s,'Thank you for reviewing this project',78,181,1030,76,35,C.white,{bold:true,name:'Thank-you title'});
  txt(s,'Enterprise Knowledge Assistant with Advanced RAG',82,274,900,38,18,'#DCEBE7');
  line(s,82,363,650,'#52717C',1);
  txt(s,'Submitted by',82,403,230,20,10,'#A9CECA',{bold:true});
  txt(s,'Somnath Singh',82,434,540,34,19,C.white,{bold:true});
  txt(s,'IIT Patna  •  USDC GenAI Development Program',82,480,600,32,14,'#DCEBE7');
  txt(s,'Answers grounded in local documents, with clear sources and an understandable user experience.',82,566,750,48,15,'#DCE2E1');
  // A small editable motif echoes the journey without introducing extra claims.
  [0,1,2].forEach(i=>{shape(s,932+i*64,324,46,46,i===2?C.coral:C.teal,{geometry:'ellipse'});if(i<2)shape(s,981+i*64,345,36,3,'#A9CECA');});
  notes(s,['Thank the reviewers for considering the project submission.'],['IIT Patna USDC GenAI Development Program Final Evaluation requirements.']);
}

const previews=path.join(BUILD,'ui-previews'); await fs.mkdir(previews,{recursive:true});
for(let i=0;i<deck.slides.items.length;i++){
  const png=await deck.export({slide:deck.slides.items[i],format:'png',scale:1});
  await fs.writeFile(path.join(previews,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await png.arrayBuffer()));
}
const montage=await deck.export({format:'webp',montage:true}); await fs.writeFile(path.join(BUILD,'ui-montage.webp'),new Uint8Array(await montage.arrayBuffer()));
await (await PresentationFile.exportPptx(deck)).save(DRAFT);
const result=await finalizePresentation({
  explicitTotalSlideCount:10,workspaceDir:ROOT,candidatePath:DRAFT,finalPath:FINAL,
  pythonExecutable:path.join(runtimeRoot,'dependencies/python/python.exe'),
  integrityValidatorPath:path.join(SKILL,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(SKILL,'inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry','--cover-role','cover'],
  requiredNativeTableOwnerSlides:[],requiredNativeChartOwnerSlides:[],fontPolicy:{basis:'default'},verifyArtifactToolImport:true,
  receiptPath:path.join(BUILD,'submission-validation-final.json'),
});
process.stdout.write(JSON.stringify({finalPath:FINAL,slideCount:deck.slides.items.length,result},null,2));
