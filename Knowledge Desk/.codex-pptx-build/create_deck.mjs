import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const runtimeRoot = 'C:/Users/somnath.singh/.cache/codex-runtimes/codex-primary-runtime';
const artifactModule = path.join(runtimeRoot, 'dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs');
const { Presentation, PresentationFile } = await import(pathToFileURL(artifactModule).href);
const { finalizePresentation } = await import(pathToFileURL(
  'C:/Users/somnath.singh/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/artifact_tool_utils.mjs',
).href);

const root = process.cwd();
process.env.RUNTIME_NODE_MODULES = path.join(runtimeRoot, 'dependencies/node/node_modules');
const buildDir = path.join(root, '.codex-pptx-build');
const outputDir = path.join(root, 'deliverables');
const finalPath = path.join(outputDir, 'Knowledge_Desk_Project_Overview.pptx');
const draftPath = path.join(buildDir, 'candidate.pptx');
const W = 1280;
const H = 720;
const C = {
  navy: '#102637',
  navy2: '#193A4C',
  teal: '#287F7B',
  tealLight: '#DCEBE7',
  coral: '#DF765D',
  ink: '#1B2D38',
  muted: '#586B75',
  paper: '#F5F3ED',
  white: '#FFFFFF',
  line: '#D7DDD9',
  soft: '#EAEDE8',
  gold: '#D4AA61',
};
const FONT = 'Arial';
const presentation = Presentation.create({ slideSize: { width: W, height: H } });

function rect(slide, x, y, w, h, fill, options = {}) {
  return slide.shapes.add({
    geometry: options.geometry || 'rect',
    name: options.name || 'shape',
    position: { left: x, top: y, width: w, height: h },
    fill,
    line: { style: 'solid', fill: options.stroke || 'none', width: options.stroke ? (options.strokeWidth || 1) : 0 },
    ...(options.radius ? { borderRadius: options.radius } : {}),
  });
}

function text(slide, value, x, y, w, h, size, color = C.ink, options = {}) {
  const box = slide.shapes.add({
    geometry: 'textbox',
    name: options.name || 'text',
    position: { left: x, top: y, width: w, height: h },
    fill: 'none',
    line: { style: 'solid', fill: 'none', width: 0 },
  });
  box.text = value;
  box.text.style = {
    typeface: FONT,
    fontSize: `${size}pt`,
    color,
    bold: Boolean(options.bold),
    alignment: options.align || 'left',
    verticalAlignment: options.valign || 'top',
    wrap: 'square',
    autoFit: 'shrinkText',
    insets: 0,
  };
  return box;
}

function addHeader(slide, section, title, subtitle, page) {
  slide.background.fill = C.paper;
  text(slide, section.toUpperCase(), 76, 42, 600, 22, 10.5, C.teal, { bold: true, name: 'Section label' });
  text(slide, title, 76, 78, 1128, 60, 30, C.navy, { bold: true, name: 'Title' });
  const cleanSubtitle = subtitle.replace(/[.!?]\s*$/, '');
  text(slide, cleanSubtitle, 78, 145, 1085, 52, 16, C.muted, { name: 'Subtitle' });
  rect(slide, 78, 674, 1124, 1, C.line, { name: 'Footer rule' });
  text(slide, 'KNOWLEDGE DESK  •  PROJECT OVERVIEW', 78, 684, 620, 17, 9, C.muted, { name: 'Footer' });
  text(slide, String(page).padStart(2, '0'), 1150, 681, 48, 20, 10, C.teal, { bold: true, align: 'right', name: 'Page number' });
}

function node(slide, x, y, w, h, number, heading, detail, fill = C.white) {
  rect(slide, x, y, w, h, fill, { stroke: C.line, strokeWidth: 1, radius: 'rounded-lg', name: `Step ${number}` });
  rect(slide, x + 18, y + 18, 32, 32, C.teal, { geometry: 'ellipse', name: `Step ${number} marker` });
  text(slide, String(number), x + 18, y + 23, 32, 22, 12, C.white, { bold: true, align: 'center', valign: 'middle' });
  text(slide, heading, x + 62, y + 18, w - 82, 44, 16, C.navy, { bold: true });
  text(slide, detail, x + 18, y + 72, w - 36, h - 86, 12.5, C.muted);
}

function rule(slide, x, y, w, color = C.line, height = 2) {
  rect(slide, x, y, w, height, color);
}

function addNotes(slide, cues, sources) {
  const sections = [];
  if (cues.length) sections.push('Notes\n' + cues.map(x => `• ${x}`).join('\n'));
  if (sources.length) sections.push('Sources\n' + sources.map(x => `• ${x}`).join('\n'));
  slide.speakerNotes.text = sections.join('\n\n');
}

// Cover: generated editorial artwork is an illustration, not a screenshot or product claim.
{
  const slide = presentation.slides.add();
  slide.background.fill = C.navy;
  const bytes = await fs.readFile(path.join(buildDir, 'cover.png'));
  const blob = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  slide.images.add({ blob, contentType: 'image/png', alt: 'Illustration of local documents flowing through search into a grounded answer', fit: 'cover', position: { left: 0, top: 0, width: W, height: H } });
  // A translucent-free dark panel preserves strong contrast while keeping the generated art visible.
  rect(slide, 0, 0, 465, H, C.navy, { name: 'Cover title field' });
  rect(slide, 76, 92, 56, 5, C.coral, { name: 'Cover accent' });
  text(slide, 'KNOWLEDGE DESK', 76, 124, 360, 26, 12, '#B9D5D0', { bold: true, name: 'Cover kicker' });
  text(slide, 'Answers grounded\nin local documents', 76, 190, 375, 152, 35, C.white, { bold: true, name: 'Cover title' });
  text(slide, 'A clear walkthrough of the project requirements, architecture, and current safeguards', 78, 374, 340, 94, 17, '#E4E9E7', { name: 'Cover subtitle' });
  text(slide, 'PROJECT OVERVIEW  |  FINAL EVALUATION', 78, 610, 345, 24, 10, '#B9D5D0', { bold: true, name: 'Cover footer' });
  addNotes(slide, ['The cover artwork is a generated illustration of the document-to-answer flow.'], ['IIT Patna USDC GenAI Development Program Final Evaluation requirements (project document).']);
}

// Requirement 1: ingestion and local knowledge preparation.
{
  const slide = presentation.slides.add();
  addHeader(slide, '01  •  Document ingestion', '1. Turn local files into searchable passages', 'The system prepares each supported document once, then keeps its source details attached to every passage.', 2);
  const y = 256, h = 206, w = 248, gap = 28, x0 = 78;
  node(slide, x0, y, w, h, 1, 'Local folder', 'PDF and TXT files are read from the configured data folder.', C.white);
  node(slide, x0 + (w + gap), y, w, h, 2, 'Clean and split', 'Text is normalized and divided into overlapping chunks.', C.white);
  node(slide, x0 + 2 * (w + gap), y, w, h, 3, 'Create embeddings', 'OpenAI turns each chunk into a numeric meaning representation.', C.white);
  node(slide, x0 + 3 * (w + gap), y, w, h, 4, 'Save search index', 'FAISS stores the vectors locally; a fingerprint detects changes.', C.white);
  [x0 + w + 4, x0 + 2 * (w + gap) - 24, x0 + 3 * (w + gap) - 24].forEach(x => rect(slide, x, y + 99, 20, 3, C.coral));
  rule(slide, 78, 508, 1124, C.line, 1);
  text(slide, 'What stays attached', 80, 530, 220, 24, 14, C.navy, { bold: true });
  text(slide, 'File name  ·  PDF page when available  ·  chunk ID', 80, 562, 560, 26, 15, C.ink);
  text(slide, 'Why it helps', 710, 530, 220, 24, 14, C.teal, { bold: true });
  text(slide, 'Search can point back to a readable place in the original document.', 710, 562, 470, 50, 14, C.muted);
  addNotes(slide, ['The source files and FAISS index are stored locally. Document text is sent to OpenAI for embedding, so only approved material should be used.'], ['IIT Patna USDC GenAI Development Program Final Evaluation requirements.', 'Current implementation: backend/loader.py and backend/retriever_faiss.py.']);
}

// Requirement 2: basic semantic retrieval.
{
  const slide = presentation.slides.add();
  addHeader(slide, '02  •  Basic retrieval', '2. Search for meaning, not only matching words', 'Vector search can find a passage even when the question uses different wording from the document.', 3);
  rect(slide, 82, 263, 274, 198, C.navy, { radius: 'rounded-lg' });
  text(slide, 'QUESTION', 106, 287, 220, 20, 10, '#A9CECA', { bold: true });
  text(slide, '“How much time can I take off?”', 106, 327, 220, 82, 19, C.white, { bold: true });
  text(slide, 'The wording may differ from the policy.', 106, 416, 220, 35, 11.5, '#DFE8E5');
  rect(slide, 402, 342, 100, 3, C.coral);
  rect(slide, 510, 257, 260, 208, C.tealLight, { radius: 'rounded-lg' });
  text(slide, 'MEANING SEARCH', 535, 283, 210, 22, 11, C.teal, { bold: true });
  text(slide, 'Question vector', 535, 331, 200, 30, 17, C.navy, { bold: true });
  text(slide, 'Compared with vectors for local document chunks', 535, 373, 205, 70, 13, C.muted);
  rect(slide, 792, 342, 100, 3, C.coral);
  text(slide, 'CLOSEST PASSAGES', 918, 260, 280, 22, 11, C.teal, { bold: true });
  [['Leave policy', '“Employees may request annual leave…”'], ['Time off', '“Leave requests are subject to…”'], ['Approval', '“Managers review requests…”']].forEach((row, i) => {
    const yy = 300 + i * 70;
    rule(slide, 918, yy + 54, 282, C.line, 1);
    text(slide, row[0], 918, yy, 272, 22, 14, C.navy, { bold: true });
    text(slide, row[1], 918, yy + 26, 280, 28, 11, C.muted);
  });
  text(slide, 'The examples are illustrative. The actual passages depend on the documents in the local folder.', 82, 535, 1090, 36, 12, C.muted, { bold: true });
  addNotes(slide, ['Semantic search is one retrieval path; keyword search is added in the next step. Example policy wording is illustrative only.'], ['IIT Patna USDC GenAI Development Program Final Evaluation requirements.', 'Current implementation: backend/retriever_faiss.py and backend/hybrid_retriever.py.']);
}

// Requirement 3: hybrid semantic and keyword search.
{
  const slide = presentation.slides.add();
  addHeader(slide, '03  •  Hybrid search', '3. Combine meaning search with exact-word search', 'Two search methods cover different ways people ask questions; reciprocal-rank fusion combines their result lists.', 4);
  node(slide, 86, 257, 320, 140, 1, 'Vector search', 'Finds related meaning, even when wording differs.', C.tealLight);
  node(slide, 86, 430, 320, 140, 2, 'BM25 keyword search', 'Finds passages that share important terms.', C.white);
  rect(slide, 439, 326, 86, 3, C.coral);
  rect(slide, 439, 499, 86, 3, C.coral);
  rect(slide, 518, 326, 3, 176, C.coral);
  rect(slide, 519, 413, 84, 3, C.coral);
  rect(slide, 597, 322, 290, 188, C.navy, { radius: 'rounded-lg' });
  text(slide, 'RECIPROCAL-RANK FUSION', 623, 349, 240, 20, 10, '#A9CECA', { bold: true });
  text(slide, 'Blend the rankings', 623, 390, 240, 30, 18, C.white, { bold: true });
  text(slide, 'A passage ranks well if either method finds it near the top.', 623, 434, 220, 54, 12.5, '#DFE8E5');
  rect(slide, 916, 413, 70, 3, C.coral);
  text(slide, 'CANDIDATE PASSAGES', 1006, 335, 185, 22, 10.5, C.teal, { bold: true });
  for (let i = 0; i < 4; i++) {
    rect(slide, 1007, 375 + i * 40, 176 - i * 18, 14, i === 0 ? C.teal : C.soft, { radius: 'rounded-sm' });
  }
  text(slide, 'These candidates move on to reranking.', 1006, 548, 194, 42, 12, C.muted);
  addNotes(slide, ['The configured candidate counts control how many items from each search path can take part. The diagram describes the sequence, not measured search quality.'], ['IIT Patna USDC GenAI Development Program Final Evaluation requirements.', 'Current implementation: backend/retriever_bm25.py and backend/hybrid_retriever.py.']);
}

// Requirement 4: reranking.
{
  const slide = presentation.slides.add();
  addHeader(slide, '04  •  Reranking', '4. Reorder candidates before building the answer context', 'A local cross-encoder compares the question with each candidate passage, then the best-ranked full passages are passed forward.', 5);
  text(slide, 'QUESTION', 82, 248, 210, 20, 10, C.teal, { bold: true });
  rect(slide, 82, 278, 410, 75, C.navy, { radius: 'rounded-lg' });
  text(slide, '“What is the leave request process?”', 104, 300, 365, 32, 17, C.white, { bold: true });
  text(slide, 'CANDIDATE CHUNKS', 82, 392, 245, 20, 10, C.teal, { bold: true });
  [['Request form', 1], ['Leave entitlement', 2], ['Approval steps', 3]].forEach(([label, rank], i) => {
    const yy = 422 + i * 53;
    rect(slide, 82, yy, 410, 39, C.white, { stroke: C.line, radius: 'rounded-md' });
    text(slide, `${rank}.   ${label}`, 101, yy + 9, 355, 22, 13, C.ink, { bold: i === 0 });
  });
  rect(slide, 524, 328, 94, 3, C.coral);
  rect(slide, 625, 272, 300, 234, C.tealLight, { radius: 'rounded-lg' });
  text(slide, 'LOCAL CROSS-ENCODER', 651, 300, 245, 20, 10.5, C.teal, { bold: true });
  text(slide, 'Question + passage', 651, 349, 244, 31, 18, C.navy, { bold: true });
  text(slide, 'The model scores how closely each pair relates.', 651, 393, 235, 56, 13, C.muted);
  text(slide, 'This step ranks text; it does not write or verify the answer.', 651, 456, 237, 34, 11, C.muted, { bold: true });
  rect(slide, 953, 328, 80, 3, C.coral);
  text(slide, 'FINAL CONTEXT', 1050, 293, 170, 20, 10.5, C.teal, { bold: true });
  rect(slide, 1050, 333, 145, 50, C.navy2, { radius: 'rounded-md' });
  text(slide, 'Full top chunks', 1062, 348, 123, 21, 12, C.white, { bold: true, align: 'center' });
  text(slide, 'Passed to answer generation', 1048, 400, 160, 40, 11.5, C.muted, { align: 'center' });
  addNotes(slide, ['The cross-encoder is used as a ranking model. The current implementation does not apply a minimum score cutoff or a separate answer-support check.'], ['IIT Patna USDC GenAI Development Program Final Evaluation requirements.', 'Current implementation: backend/hybrid_retriever.py.']);
}

// Requirement 5: conversation context and answer generation.
{
  const slide = presentation.slides.add();
  addHeader(slide, '05  •  Conversational memory', '5. Use recent turns to understand follow-up questions', 'The browser keeps saved conversations and sends recent turns with the question; the API uses them for that request only.', 6);
  const columns = [
    { x: 80, title: 'Earlier turn', body: '“What is the annual leave policy?”', color: C.soft },
    { x: 390, title: 'Follow-up', body: '“How do I request it?”', color: C.tealLight },
    { x: 700, title: 'Query rewrite', body: 'Connects “it” to annual leave for search.', color: C.white },
    { x: 1010, title: 'Answer', body: 'Uses the original question with retrieved context.', color: C.navy },
  ];
  columns.forEach((item, i) => {
    rect(slide, item.x, 285, 215, 180, item.color, { stroke: item.color === C.white ? C.line : undefined, radius: 'rounded-lg' });
    text(slide, item.title.toUpperCase(), item.x + 18, 310, 178, 20, 10, item.color === C.navy ? '#A9CECA' : C.teal, { bold: true });
    text(slide, item.body, item.x + 18, 353, 178, 86, 14, item.color === C.navy ? C.white : C.ink, { bold: i === 1 || i === 3 });
    if (i < columns.length - 1) rect(slide, item.x + 223, 373, 72, 3, C.coral);
  });
  rule(slide, 80, 510, 1120, C.line, 1);
  text(slide, 'Saved in the browser', 82, 535, 275, 24, 14, C.navy, { bold: true });
  text(slide, 'Conversations use localStorage; reset clears the selected conversation.', 82, 568, 520, 40, 12.5, C.muted);
  text(slide, 'Sent for each API request', 682, 535, 275, 24, 14, C.teal, { bold: true });
  text(slide, 'The API does not persist browser history. Recent context is sent to OpenAI for rewriting and answering.', 682, 568, 500, 50, 12.5, C.muted);
  addNotes(slide, ['Browser history and API context are related but not the same: localStorage keeps saved conversations; the API receives a bounded recent history on each request and does not save it.'], ['IIT Patna USDC GenAI Development Program Final Evaluation requirements.', 'Current implementation: frontend/src/services/conversationStore.ts, frontend/src/App.tsx, backend/llmResponse.py, and api/app.py.']);
}

// Requirement 6: source citations.
{
  const slide = presentation.slides.add();
  addHeader(slide, '06  •  Source citations', '6. Turn model source IDs into readable references', 'The answer model cites retrieved passages by ID; the service maps known IDs to numbered sources for the interface.', 7);
  rect(slide, 82, 275, 300, 206, C.navy, { radius: 'rounded-lg' });
  text(slide, 'MODEL ANSWER', 108, 302, 240, 20, 10, '#A9CECA', { bold: true });
  text(slide, '“Requests go through a manager [S1].”', 108, 350, 238, 72, 16, C.white, { bold: true });
  rect(slide, 412, 375, 80, 3, C.coral);
  rect(slide, 501, 275, 323, 206, C.tealLight, { radius: 'rounded-lg' });
  text(slide, 'BACKEND MAPPING', 527, 302, 250, 20, 10, C.teal, { bold: true });
  text(slide, 'Keep only retrieved IDs', 527, 347, 255, 30, 17, C.navy, { bold: true });
  text(slide, 'Convert [S1] to [1] and attach file, page, and chunk details.', 527, 390, 250, 68, 13, C.muted);
  rect(slide, 851, 375, 80, 3, C.coral);
  text(slide, 'REACT SOURCE LIST', 948, 302, 246, 20, 10, C.teal, { bold: true });
  rect(slide, 948, 346, 245, 95, C.white, { stroke: C.line, radius: 'rounded-lg' });
  text(slide, '[1]  Leave_Policy.pdf', 968, 365, 205, 24, 14, C.navy, { bold: true });
  text(slide, 'Page 4  ·  chunk reference', 968, 400, 205, 20, 11, C.muted);
  rect(slide, 82, 523, 1120, 64, '#F2E8D8', { radius: 'rounded-md' });
  text(slide, 'A citation points to a retrieved source. It does not independently prove that the source supports the sentence.', 104, 542, 1073, 30, 14, C.navy, { bold: true, valign: 'middle' });
  addNotes(slide, ['Unknown source IDs are removed. This is a traceability step, not an independent claim-to-evidence verification step. The example file and text are illustrative.'], ['IIT Patna USDC GenAI Development Program Final Evaluation requirements.', 'Current implementation: backend/llmResponse.py and backend/rag_service.py.']);
}

// Requirement 7: React interface.
{
  const slide = presentation.slides.add();
  addHeader(slide, '07  •  User interface', '7. Give the user a simple place to ask and review', 'The selected interface is React. It brings together chat, saved conversations, sources, reset, and basic error feedback.', 8);
  // A deliberately simple editable interface sketch, not a screenshot of the live app.
  rect(slide, 82, 247, 640, 352, C.white, { stroke: C.line, radius: 'rounded-lg' });
  rect(slide, 82, 247, 145, 352, C.navy, { radius: 'rounded-lg' });
  text(slide, 'CONVERSATIONS', 100, 272, 115, 20, 9, '#A9CECA', { bold: true });
  ['Policy questions', 'Leave request', 'Travel guidance'].forEach((label, i) => text(slide, label, 100, 316 + i * 42, 120, 22, 10.5, i === 0 ? C.white : '#D4DFDE', { bold: i === 0 }));
  text(slide, 'Clear selected chat', 100, 551, 120, 20, 9.5, '#A9CECA');
  text(slide, 'USER', 256, 278, 90, 16, 9, C.teal, { bold: true });
  rect(slide, 256, 305, 409, 48, C.soft, { radius: 'rounded-md' });
  text(slide, 'What does the policy say about leave?', 274, 320, 370, 22, 11.5, C.ink);
  text(slide, 'ANSWER', 256, 378, 100, 16, 9, C.teal, { bold: true });
  text(slide, 'The retrieved passages explain the request steps…', 256, 407, 408, 45, 12, C.ink);
  text(slide, '[1] Leave_Policy.pdf · p. 4', 256, 462, 310, 20, 10, C.teal, { bold: true });
  rect(slide, 256, 520, 409, 43, C.paper, { stroke: C.line, radius: 'rounded-md' });
  text(slide, 'Ask a question…', 273, 533, 280, 18, 10.5, C.muted);
  text(slide, 'INTERFACE INCLUDES', 786, 260, 385, 20, 10, C.teal, { bold: true });
  const features = [
    ['Chat', 'Ask a question and view the answer.'],
    ['History and reset', 'Return to saved chats or clear one.'],
    ['Sources and errors', 'Open source details and see request failures.'],
  ];
  features.forEach(([head, body], i) => {
    const yy = 307 + i * 88;
    text(slide, head, 786, yy, 365, 24, 15, C.navy, { bold: true });
    text(slide, body, 786, yy + 31, 383, 36, 12.5, C.muted);
    if (i < 2) rule(slide, 786, yy + 72, 386, C.line, 1);
  });
  text(slide, 'The sketch is illustrative. Conversation history is saved in this browser.', 786, 584, 385, 28, 10.5, C.muted);
  addNotes(slide, ['The visible chat sketch is illustrative, not a screenshot. The agreed product uses React and keeps conversations in browser localStorage.'], ['IIT Patna USDC GenAI Development Program Final Evaluation requirements.', 'Current implementation: frontend/src/App.tsx, frontend/src/components/, and frontend/src/services/conversationStore.ts.']);
}

// Requirement 8: hallucination handling and current gap.
{
  const slide = presentation.slides.add();
  addHeader(slide, '08  •  Hallucination handling', '8. Handle missing evidence and be clear about the limit', 'The project has prompt guidance and an empty-retrieval fallback, but it does not independently check whether each answer claim is supported.', 9);
  text(slide, 'CURRENT FLOW', 84, 256, 320, 20, 10, C.teal, { bold: true });
  rect(slide, 84, 295, 320, 94, C.white, { stroke: C.line, radius: 'rounded-lg' });
  text(slide, 'No passages found', 106, 317, 265, 25, 16, C.navy, { bold: true });
  text(slide, 'Return “not found” with no sources.', 106, 351, 262, 24, 12.5, C.muted);
  rect(slide, 84, 412, 320, 94, C.white, { stroke: C.line, radius: 'rounded-lg' });
  text(slide, 'Passages found', 106, 434, 265, 25, 16, C.navy, { bold: true });
  text(slide, 'Prompt asks the model to stay grounded.', 106, 468, 262, 24, 12.5, C.muted);
  rect(slide, 84, 529, 320, 64, '#F2E8D8', { radius: 'rounded-md' });
  text(slide, 'If passages are irrelevant, the model is trusted to abstain.', 103, 546, 280, 38, 12, C.navy, { bold: true });
  rect(slide, 454, 251, 2, 350, C.line);
  text(slide, 'CURRENT GAP', 496, 256, 220, 20, 10, C.coral, { bold: true });
  text(slide, 'No independent relevance or claim-support gate', 496, 295, 650, 54, 22, C.navy, { bold: true });
  text(slide, 'A reranker orders passages, but the application does not reject a low score or verify each sentence against its cited passage.', 496, 370, 656, 78, 15, C.muted);
  text(slide, 'PRACTICAL NEXT STEP', 496, 482, 260, 20, 10, C.teal, { bold: true });
  text(slide, 'Evaluate real questions and set a relevance cutoff before answering. Treat the cutoff as a heuristic and check supported, unsupported, and follow-up cases.', 496, 516, 654, 75, 14, C.ink);
  addNotes(slide, ['This description matches the current implementation. A score cutoff is a possible next step, not an existing feature or a guarantee of correctness.'], ['IIT Patna USDC GenAI Development Program Final Evaluation requirements.', 'Current implementation: backend/llmResponse.py, backend/rag_service.py, and backend/hybrid_retriever.py.']);
}

// Privacy boundary: precise and accessible explanation for the presentation audience.
{
  const slide = presentation.slides.add();
  addHeader(slide, 'Privacy and operating model', 'Keep the workflow local; understand what leaves the machine', 'Documents and the search index stay on the local machine; selected text and question context go to OpenAI.', 10);
  const x1 = 84, x2 = 658;
  text(slide, 'STAYS ON THIS MACHINE', x1, 252, 450, 22, 11, C.teal, { bold: true });
  rule(slide, x1, 286, 500, C.teal, 3);
  const local = ['Original PDF and TXT files', 'FAISS vector index', 'Saved browser conversations'];
  local.forEach((v, i) => {
    rect(slide, x1, 316 + i * 70, 18, 18, C.teal, { geometry: 'ellipse' });
    text(slide, v, x1 + 34, 312 + i * 70, 445, 28, 15, C.ink);
  });
  text(slide, 'SENT TO OPENAI', x2, 252, 450, 22, 11, C.coral, { bold: true });
  rule(slide, x2, 286, 500, C.coral, 3);
  const external = ['Document text for embedding', 'Question and retrieved context', 'Relevant recent conversation for rewriting and answering'];
  external.forEach((v, i) => {
    rect(slide, x2, 316 + i * 70, 18, 18, C.coral, { geometry: 'ellipse' });
    text(slide, v, x2 + 34, 312 + i * 70, 445, 40, 15, C.ink);
  });
  rect(slide, 84, 555, 1074, 55, C.navy, { radius: 'rounded-md' });
  text(slide, 'Single local user  ·  API bound to localhost  ·  No authentication or multi-user access controls', 106, 572, 1030, 24, 13, C.white, { bold: true, valign: 'middle' });
  addNotes(slide, ['Use only documents approved for processing by the configured OpenAI services. The API should remain bound to localhost while authentication and access controls are absent.'], ['Current project guidance in AGENTS.md: Privacy and current limits.']);
}

// Close with a concrete evaluation path rather than a claim of verified live quality.
{
  const slide = presentation.slides.add();
  addHeader(slide, 'Review and acceptance', 'A practical path to confirm the project works well', 'Automated checks cover code and build health; representative questions are still needed to assess live retrieval and answer quality.', 11);
  const items = [
    ['1', 'Supported question', 'Answer uses relevant passages and matching source details.'],
    ['2', 'Unsupported question', 'No useful retrieval leads to a clear “not found” response.'],
    ['3', 'Follow-up question', 'Recent context resolves references without changing the subject.'],
    ['4', 'New topic', 'The answer does not carry unrelated details from the prior turn.'],
  ];
  items.forEach(([n, head, body], i) => {
    const yy = 247 + i * 82;
    rect(slide, 84, yy, 46, 46, i < 2 ? C.teal : C.navy, { geometry: 'ellipse' });
    text(slide, n, 84, yy + 11, 46, 22, 13, C.white, { bold: true, align: 'center' });
    text(slide, head, 156, yy + 1, 255, 24, 16, C.navy, { bold: true });
    text(slide, body, 420, yy + 2, 720, 40, 13, C.muted);
    if (i < items.length - 1) rule(slide, 156, yy + 62, 984, C.line, 1);
  });
  rect(slide, 84, 593, 1084, 47, C.tealLight, { radius: 'rounded-md' });
  text(slide, 'Recorded checks: Python tests, Ruff, TypeScript typecheck, and Vite build passed. Live answer quality still needs document-based review.', 103, 606, 1048, 25, 11.5, C.navy, { bold: true, valign: 'middle' });
  addNotes(slide, ['The final acceptance review should use real, approved local documents. Automated checks do not establish live model quality.'], ['Current project guidance in AGENTS.md: Verification and Current implementation and acceptance checks.', 'IIT Patna USDC GenAI Development Program Final Evaluation requirements.']);
}

await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });
await (await PresentationFile.exportPptx(presentation)).save(draftPath);

// Render individual slides and an overview so the finished deck can be inspected.
const previewDir = path.join(buildDir, 'previews');
await fs.mkdir(previewDir, { recursive: true });
for (let index = 0; index < presentation.slides.items.length; index++) {
  const slide = presentation.slides.items[index];
  const png = await presentation.export({ slide, format: 'png', scale: 1 });
  await fs.writeFile(path.join(previewDir, `slide-${String(index + 1).padStart(2, '0')}.png`), new Uint8Array(await png.arrayBuffer()));
}
const montage = await presentation.export({ format: 'webp', montage: true });
await fs.writeFile(path.join(buildDir, 'montage.webp'), new Uint8Array(await montage.arrayBuffer()));

const result = await finalizePresentation({
  explicitTotalSlideCount: 11,
  workspaceDir: root,
  candidatePath: draftPath,
  finalPath,
  pythonExecutable: path.join(runtimeRoot, 'dependencies/python/python.exe'),
  integrityValidatorPath: 'C:/Users/somnath.singh/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/inspect_presentation_package_integrity.py',
  layoutValidatorPath: 'C:/Users/somnath.singh/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations/container_tools/inspect_presentation_layout_geometry.py',
  layoutArgs: ['--expected-slide-size-emu', '12192000,6858000', '--validate-bullet-geometry', '--cover-role', 'cover'],
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
  fontPolicy: { basis: 'default' },
  verifyArtifactToolImport: true,
  receiptPath: path.join(buildDir, 'validation.json'),
});
process.stdout.write(JSON.stringify({ finalPath, slideCount: presentation.slides.items.length, result }, null, 2));
