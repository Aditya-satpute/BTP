import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const RUNTIME = 'C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const { Presentation, PresentationFile } = await import(pathToFileURL(RUNTIME).href);

const ROOT = 'D:/BTP_Project';
const OUT = `${ROOT}/outputs/BTP_end_term_presentation.pptx`;
const PREVIEW = `${ROOT}/tmp/ppt-build/rendered`;
const logo = `${ROOT}/tmp/ppt-template-package/unzipped/ppt/media/image1.png`;
const phpDiagram = `${ROOT}/tmp/ppt-template-package/unzipped/ppt/media/image4.jpeg`;
const original = `${ROOT}/artifacts/raw_f364.png`;
const annotated = `${ROOT}/artifacts/results/4a6d27d4db2e/annotation_frame_000201.jpg`;
const stage1 = `${ROOT}/artifacts/results/4a6d27d4db2e/stage_01_tube_roi.jpg`;
const stage2 = `${ROOT}/artifacts/report_figures/figure_2_2_time_tube_map.png`;
const stage3 = `${ROOT}/artifacts/report_figures/figure_2_3_persistence_mask.png`;
const B = {
  logo: await fs.readFile(logo),
  php: await fs.readFile(phpDiagram),
  original: await fs.readFile(original),
  annotated: await fs.readFile(annotated),
  stage1: await fs.readFile(stage1),
  stage2: await fs.readFile(stage2),
  stage3: await fs.readFile(stage3),
};

// Exact colors extracted from the supplied PowerPoint template.
const C = {navy:'#203864', blue:'#4472C4', mid:'#2F5597', pale:'#EAF0F8', pale2:'#F6F8FC', orange:'#E49A59', ink:'#1F2937', muted:'#526173', line:'#9DB2D5', white:'#FFFFFF', green:'#4F7B63'};
const FONT = 'Calibri';
const deck = Presentation.create({slideSize:{width:1280,height:720}});

function box(slide, x,y,w,h, fill=C.white, line=C.line, radius='roundRect') {
  return slide.shapes.add({geometry:radius, position:{left:x,top:y,width:w,height:h}, fill, line:{style:'solid',fill:line,width:1}});
}
function txt(slide, text, x,y,w,h, size=20, color=C.ink, opts={}) {
  const s=slide.shapes.add({geometry:'textbox',name:opts.name||'Body text',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
  s.text=text;
  s.text.style={fontSize:`${size}pt`,typeface:FONT,color,bold:!!opts.bold,italic:!!opts.italic,alignment:opts.align||'left',verticalAlignment:opts.valign||'middle',autoFit:'shrinkText',wrap:'square',insets:opts.insets??4};
  return s;
}
function pill(slide,label,x,y,w,fill=C.pale,color=C.mid){box(slide,x,y,w,30,fill,fill);txt(slide,label,x,y,w,30,11,color,{bold:true,align:'center'});}
function bodySlide(title, n, subtitle='') {
  const s=deck.slides.add(); s.background.fill=C.pale2;
  s.shapes.add({geometry:'rect',position:{left:0,top:0,width:1040,height:92},fill:C.navy,line:{style:'solid',fill:C.navy,width:0}});
  s.shapes.add({geometry:'rect',position:{left:1040,top:0,width:240,height:92},fill:C.pale,line:{style:'solid',fill:C.pale,width:0}});
  txt(s,title,56,19,930,55,27,C.white,{bold:true,name:'Title'});
  txt(s,String(n).padStart(2,'0'),1115,19,90,54,22,C.mid,{bold:true,align:'center',name:'Slide number'});
  s.shapes.add({geometry:'rect',position:{left:0,top:92,width:1280,height:5},fill:C.blue,line:{style:'solid',fill:C.blue,width:0}});
  if(subtitle) txt(s,subtitle,58,105,1155,30,13,C.muted,{italic:true,name:'Subtitle'});
  s.images.add({blob:B.logo,contentType:'image/png',alt:'IIT Patna logo',fit:'contain',position:{left:22,top:674,width:29,height:29}});
  txt(s,'BTP End-Term Presentation',62,679,250,20,9,C.muted,{name:'Footer'});
  txt(s,String(n),1200,679,35,20,9,C.muted,{align:'right',name:'Footer slide number'});
  return s;
}
function notes(slide,cues,sources){slide.speakerNotes.text=[`Notes\n${cues.join('\n')}\n\nSources\n${sources.join('\n')}`];}
function line(slide,x1,y1,x2,y2,color=C.line,width=2){slide.shapes.add({geometry:'line',position:{left:Math.min(x1,x2),top:Math.min(y1,y2),width:Math.abs(x2-x1),height:Math.abs(y2-y1)},fill:'none',line:{style:'solid',fill:color,width}});}
function arrow(slide,x1,y1,x2,y2,color=C.blue){slide.shapes.add({geometry:'line',position:{left:Math.min(x1,x2),top:Math.min(y1,y2),width:Math.abs(x2-x1),height:Math.abs(y2-y1)},fill:'none',line:{style:'solid',fill:color,width:2,endArrowType:'triangle'}});}
function iconCircle(slide,label,x,y,fill=C.blue){slide.shapes.add({geometry:'ellipse',position:{left:x,top:y,width:50,height:50},fill,line:{style:'solid',fill,width:0}});txt(slide,label,x,y,50,50,16,C.white,{bold:true,align:'center'});}

// 1 Cover
{
 const s=deck.slides.add(); s.background.fill=C.pale;
 s.shapes.add({geometry:'rect',position:{left:0,top:0,width:1280,height:720},fill:{type:'gradient',gradientKind:'linear',angleDeg:0,stops:[{offset:0,color:'#F6F8FC'},{offset:100000,color:'#DAE3F3'}]},line:{style:'solid',fill:'none',width:0}});
 s.images.add({blob:B.logo,contentType:'image/png',alt:'IIT Patna logo',fit:'contain',position:{left:1080,top:42,width:130,height:100}});
 txt(s,'B.TECH. PROJECT · END-TERM PRESENTATION',90,80,760,35,14,C.mid,{bold:true,name:'Kicker'});
 txt(s,'Automated Analysis of\nVapour Plug Dynamics in a\nPulsating Heat Pipe',90,145,880,245,38,C.navy,{bold:true,name:'Title'});
 s.shapes.add({geometry:'rect',position:{left:92,top:414,width:110,height:6},fill:C.orange,line:{style:'solid',fill:C.orange,width:0}});
 txt(s,'Experimental flow visualization with computer vision and machine learning',90,438,965,50,20,C.ink,{name:'Subtitle'});
 box(s,90,548,500,95,C.white,C.line); box(s,620,548,500,95,C.white,C.line);
 txt(s,'PRESENTED BY',112,561,160,18,10,C.muted,{bold:true}); txt(s,'[Student Name]  ·  [Roll Number]',112,584,440,32,17,C.navy,{bold:true});
 txt(s,'SUPERVISOR',642,561,160,18,10,C.muted,{bold:true}); txt(s,'[Supervisor Name]',642,584,440,32,17,C.navy,{bold:true});
 txt(s,'Department of Mechanical Engineering · Indian Institute of Technology Patna',90,670,1050,20,10,C.muted);
 notes(s,['Open with the problem: quantitative bubble dynamics from experimental videos.'],['Anand Kumar, Research by Anand Kumar, thesis supplied by the user.']);
}

// 2 PHP working
{
 const s=bodySlide('Working Principle of a Pulsating Heat Pipe',2);
 s.images.add({blob:B.php,contentType:'image/jpeg',alt:'U-shaped pulsating heat pipe schematic from Anand Kumar thesis',fit:'contain',position:{left:70,top:150,width:535,height:440}});
 const steps=[['1','Evaporator','Liquid absorbs heat'],['2','Expansion','Vapour plugs push liquid slugs'],['3','Oscillation','Pressure differences drive motion'],['4','Condenser','Heat is rejected and vapour condenses']];
 steps.forEach((d,i)=>{const y=155+i*105;box(s,660,y,520,82,C.white,C.line);iconCircle(s,d[0],680,y+16,i===3?C.orange:C.blue);txt(s,d[1],750,y+10,380,28,18,C.navy,{bold:true});txt(s,d[2],750,y+39,390,28,15,C.ink);if(i<3)arrow(s,705,y+82,705,y+104,C.mid);});
 txt(s,'A PHP transports heat through repeated formation and motion of vapour plugs and liquid slugs.',88,615,1050,40,17,C.mid,{bold:true,align:'center'});
 notes(s,['Explain the heat-transfer cycle from evaporator to condenser.'],['Anand Kumar, thesis, Chapter 1 and Figure 2.2.']);
}

// 3 gap
{
 const s=bodySlide('Sensors Measure Thermal State, Not Bubble Dynamics',3);
 pill(s,'MEASURED IN THE EXPERIMENT',70,150,300,C.pale,C.mid); pill(s,'NOT DIRECTLY MEASURED',690,150,270,C.pale,C.orange);
 const measured=[['T','T-type thermocouples','Wall temperature'],['P','Honeywell AP122','Pressure'],['Q','Rotameter','Cooling-water flow'],['DAQ','NI cDAQ + LabVIEW','Data logging']];
 measured.forEach((d,i)=>{const y=200+i*82;box(s,70,y,520,62,C.white,C.line);iconCircle(s,d[0],86,y+6,C.mid);txt(s,d[1],150,y+5,265,24,16,C.navy,{bold:true});txt(s,d[2],420,y+5,150,42,14,C.muted,{align:'right'});});
 const missing=['Vapour-plug count','Interface position','Plug size and shape','Motion and oscillation'];
 missing.forEach((d,i)=>{const y=200+i*82;box(s,690,y,490,62,C.white,C.orange);txt(s,'—',710,y+5,40,45,24,C.orange,{bold:true,align:'center'});txt(s,d,755,y+5,390,45,17,C.ink,{bold:true});});
 box(s,70,555,1110,78,C.navy,C.navy);txt(s,'Research gap',92,565,180,26,16,C.white,{bold:true});txt(s,'Manual frame review is slow and inconsistent. Our objective is automatic, repeatable bubble detection.',265,563,880,42,17,C.white,{bold:true});
 notes(s,['Contrast conventional instrumentation with the missing flow-visualization measurements.'],['Anand Kumar, thesis, Table 2.1 and experimental setup section.']);
}

// 4 timeline
{
 const s=bodySlide('Project Progress and Remaining Work',4);
 const items=[['01','Literature review','DONE'],['02','Video profiling','DONE'],['03','Tube ROI and exclusions','DONE'],['04','Bubble detection','CURRENT'],['05','Tracking and kinematics','NEXT'],['06','Slug–plug analysis','FUTURE']];
 line(s,100,330,1180,330,C.line,5);
 items.forEach((d,i)=>{const x=80+i*195; const active=i===3; iconCircle(s,d[0],x+48,305,active?C.orange:(i<3?C.green:C.mid));txt(s,d[1],x,375,150,60,16,C.navy,{bold:true,align:'center'});pill(s,d[2],x+20,452,110,C.pale,active?C.orange:(i<3?C.green:C.mid));});
 txt(s,'Current presentation scope: validated bubble detection from visualization videos',190,540,900,45,20,C.mid,{bold:true,align:'center'});
 notes(s,['Emphasize that the current milestone ends at bubble detection.'],['Project plan prepared for this BTP.']);
}

// 5 video boundary
{
 const s=bodySlide('Source Video and Analysis Boundary',5);
 s.images.add({blob:B.original,contentType:'image/png',alt:'Original experimental video frame',fit:'cover',position:{left:70,top:150,width:690,height:390},geometry:'roundRect',borderRadius:'rounded-xl'});
 box(s,795,150,385,155,C.white,C.line);txt(s,'VIDEO PROFILE',820,168,330,22,12,C.mid,{bold:true});
 const stats=[['Resolution','1280 × 720'],['Frame rate','30 fps'],['Duration','13.43 s'],['Frames','403']];stats.forEach((d,i)=>{txt(s,d[0],820,205+i*28,150,24,13,C.muted);txt(s,d[1],985,205+i*28,150,24,14,C.navy,{bold:true,align:'right'});});
 box(s,795,330,385,95,C.pale2,C.green);txt(s,'FOCUS',820,346,80,20,11,C.green,{bold:true});txt(s,'Transparent U-shaped tube',820,371,330,32,17,C.ink,{bold:true});
 box(s,795,445,385,95,C.pale2,C.orange);txt(s,'IGNORE',820,461,80,20,11,C.orange,{bold:true});txt(s,'Clamps, background and apparatus',820,486,330,32,16,C.ink,{bold:true});
 txt(s,'Tube-constrained analysis prevents detections outside the physical flow path.',100,590,1080,38,17,C.mid,{bold:true,align:'center'});
 notes(s,['Describe why the region of interest is limited to the tube.'],['Project video metadata: artifacts/profiles/metadata.json.']);
}

// 6 video comparison
{
 const s=bodySlide('Original Video and Prototype Annotations',6,'Videos are embedded in the final PowerPoint; click either panel to play.');
 box(s,65,155,555,410,C.white,C.line);box(s,660,155,555,410,C.white,C.line);
 s.images.add({blob:B.original,contentType:'image/png',alt:'Poster for original video',fit:'cover',position:{left:80,top:195,width:525,height:310}});
 s.images.add({blob:B.annotated,contentType:'image/jpeg',alt:'Poster for annotated video',fit:'cover',position:{left:675,top:195,width:525,height:310}});
 txt(s,'ORIGINAL VIDEO',80,165,525,25,14,C.navy,{bold:true,align:'center'});txt(s,'PROTOTYPE ANNOTATIONS',675,165,525,25,14,C.navy,{bold:true,align:'center'});
 [[320,325],[915,325]].forEach(([x,y])=>{s.shapes.add({geometry:'ellipse',position:{left:x,top:y,width:55,height:55},fill:'#203864CC',line:{style:'solid',fill:C.white,width:2}});txt(s,'▶',x+3,y,50,55,20,C.white,{align:'center'});});
 txt(s,'Preliminary annotations are for method demonstration and still require expert-labelled validation.',150,595,980,36,15,C.orange,{bold:true,align:'center'});
 notes(s,['Play the left video first, then the prototype output.','State clearly that the annotations are not the final accuracy claim.'],['Original and annotated videos generated within this project.']);
}

// 7 workflow
{
 const s=bodySlide('Bubble-Detection Workflow',7);
 const stages=[['01','Video input','OpenCV VideoCapture'],['02','Tube ROI','OpenCV mask'],['03','Pre-process','OpenCV gray + median'],['04','Time–tube map','NumPy matrix'],['05','Robust score','NumPy median / MAD'],['06','Persistence','SciPy morphology'],['07','Associate plugs','Hungarian matching'],['08','Annotations','OpenCV drawing']];
 stages.forEach((d,i)=>{const row=i<4?0:1;const col=i%4;const x=70+col*290;const y=165+row*210;box(s,x,y,245,125,C.white,C.line);pill(s,d[0],x+16,y+14,52,C.pale,i===7?C.orange:C.mid);txt(s,d[1],x+18,y+50,210,30,17,C.navy,{bold:true});txt(s,d[2],x+18,y+84,210,24,13,C.muted);if(col<3)arrow(s,x+245,y+62,x+280,y+62,C.blue);});
 arrow(s,1120,290,1120,365,C.blue); arrow(s,900,437,860,437,C.blue); arrow(s,610,437,570,437,C.blue); arrow(s,320,437,280,437,C.blue);
 box(s,300,600,680,42,C.navy,C.navy);txt(s,'Constraint: accept candidates only inside the tube path',300,600,680,42,16,C.white,{bold:true,align:'center'});
 notes(s,['Walk through the pipeline from raw frame to tube-constrained candidates.'],['Project implementation: app/tube_analyzer.py.']);
}

// 8 stages explained without images
{
 const s=bodySlide('Intermediate Bubble-Detection Stages',8);
 const stages=[
  ['01','Tube ROI and exclusions','Trace the tube centreline once. Sample only pixels along this path and mark clamp-covered sections as invalid.','OpenCV: polylines and binary masks'],
  ['02','Time–tube intensity map','Convert every frame to grayscale, apply median filtering, unwrap the tube into a 1D signal and stack signals over time.','OpenCV + NumPy'],
  ['03','Robust candidate scoring','Compare each tube position with its temporal median. Normalize the change using median absolute deviation and apply one video-level threshold.','NumPy + SciPy median filter'],
  ['04','Persistence and plug extraction','Remove short-lived speckles with spatiotemporal morphology. Convert continuous retained runs into plugs and associate them across frames.','SciPy morphology + Hungarian matching']
 ];
 stages.forEach((d,i)=>{const x=i%2===0?70:655;const y=i<2?150:405;box(s,x,y,555,215,C.white,C.line);pill(s,d[0],x+22,y+18,54,C.pale,C.mid);txt(s,d[1],x+92,y+13,420,35,18,C.navy,{bold:true});txt(s,d[2],x+24,y+62,507,87,15,C.ink);line(s,x+24,y+158,x+531,y+158,C.line,1);txt(s,d[3],x+24,y+168,507,28,13,C.mid,{bold:true});});
 notes(s,['Explain the operation performed at each intermediate stage; no stage image is required on this slide.'],['Project implementation: app/tube_analyzer.py.']);
}

// 9 measurements
{
 const s=bodySlide('Measurements from Detected Vapour Plugs',9,'All lengths remain in pixels until a physical scale is calibrated.');
 const vals=[['COUNT','Number of plugs'],['LENGTH  L','Axial extent'],['EQ. DIAMETER','Dₑq = √(4A/π)'],['ASPECT RATIO','L / tube diameter'],['CIRCULARITY','4πA / P²'],['OCCUPANCY','Vapour length / tube length']];
 vals.forEach((d,i)=>{const col=i%3,row=Math.floor(i/3),x=70+col*390,y=170+row*180;box(s,x,y,350,135,C.white,C.line);pill(s,String(i+1).padStart(2,'0'),x+20,y+18,50,C.pale,i===5?C.orange:C.mid);txt(s,d[0],x+84,y+18,235,26,15,C.navy,{bold:true});txt(s,d[1],x+25,y+65,300,42,18,C.ink,{bold:true,align:'center'});});
 box(s,240,565,800,60,C.navy,C.navy);txt(s,'These descriptors convert each detected plug into quantitative data.',260,575,760,38,17,C.white,{bold:true,align:'center'});
 notes(s,['Define each measurement briefly; avoid claiming physical units before calibration.'],['Measurement definitions used in the project analysis.']);
}

// 10 end targets
{
 const s=bodySlide('End-of-Project Targets',10);
 const cols=[['NOW','Validated detection',['Correct plug masks','Stable frame-wise count']],['NEXT','Bubble kinematics',['Persistent trajectories','Velocity and direction','Oscillation amplitude']],['FINAL','Slug–plug behaviour',['Lengths and spacing','Coalescence and breakup','Flow-regime comparison']]];
 cols.forEach((d,i)=>{const x=65+i*405;box(s,x,160,365,420,C.white,C.line);pill(s,d[0],x+25,185,100,C.pale,i===0?C.green:(i===1?C.mid:C.orange));txt(s,d[1],x+25,235,315,60,23,C.navy,{bold:true});d[2].forEach((v,j)=>{iconCircle(s,'✓',x+30,325+j*62,i===0?C.green:C.mid);txt(s,v,x+95,323+j*62,230,46,16,C.ink,{bold:true});});});
 txt(s,'Final objective: quantify vapour-plug motion and slug–plug characteristics from experimental videos.',105,615,1070,34,17,C.mid,{bold:true,align:'center'});
 notes(s,['Separate current achievement from planned outputs.'],['Project objective aligned with Anand Kumar thesis flow-visualization context.']);
}

// 11 methods
{
 const s=bodySlide('Current Method and Planned Models',11);
 pill(s,'CURRENT PIPELINE',70,145,200,C.pale,C.mid);pill(s,'PLANNED AFTER EXPERT LABELS',680,145,280,C.pale,C.orange);
 const current=[['OpenCV','ROI, filtering and contours'],['SciPy','Temporal persistence filtering'],['Hungarian matching','Basis for frame association']];
 const planned=[['SAM 2','Assisted mask labelling'],['YOLO11-seg','Trainable plug segmentation'],['ByteTrack / BoT-SORT','Persistent trajectories']];
 current.forEach((d,i)=>{const y=200+i*112;box(s,70,y,500,88,C.white,C.line);txt(s,d[0],95,y+12,205,30,19,C.navy,{bold:true});txt(s,d[1],95,y+45,430,24,14,C.muted);});
 planned.forEach((d,i)=>{const y=200+i*112;box(s,680,y,500,88,C.white,C.orange);txt(s,d[0],705,y+12,250,30,19,C.navy,{bold:true});txt(s,d[1],705,y+45,430,24,14,C.muted);});
 box(s,210,570,860,58,C.navy,C.navy);txt(s,'Deep learning improves only after representative, expert-verified masks are available.',230,578,820,42,16,C.white,{bold:true,align:'center'});
 notes(s,['Be transparent: the current result is classical computer vision; segmentation models are the next training stage.'],['Project software stack and planned model development.']);
}

// 12 thank you
{
 const s=deck.slides.add();s.background.fill=C.navy;
 s.images.add({blob:B.logo,contentType:'image/png',alt:'IIT Patna logo',fit:'contain',position:{left:1070,top:55,width:135,height:105}});
 txt(s,'THANK YOU',90,170,820,85,46,C.white,{bold:true,name:'Title'});txt(s,'Questions and Discussion',92,270,780,55,24,'#DAE3F3',{name:'Subtitle'});
 s.shapes.add({geometry:'rect',position:{left:92,top:355,width:120,height:7},fill:C.orange,line:{style:'solid',fill:C.orange,width:0}});
 txt(s,'Automated analysis of vapour plug dynamics in a pulsating heat pipe',92,400,900,60,19,C.white,{bold:true});
 txt(s,'Department of Mechanical Engineering · IIT Patna',92,650,700,24,11,C.line);
 notes(s,['Invite questions on the current bubble-detection milestone and the planned validation.'],['No additional source.']);
}

await fs.mkdir(path.dirname(OUT),{recursive:true});await fs.mkdir(PREVIEW,{recursive:true});
for (const [i,s] of deck.slides.items.entries()) {
 const blob=await deck.export({slide:s,format:'png',scale:1});
 await fs.writeFile(`${PREVIEW}/slide-${String(i+1).padStart(2,'0')}.png`,new Uint8Array(await blob.arrayBuffer()));
}
const montage=await deck.export({format:'png',montage:true});
await fs.writeFile(`${PREVIEW}/montage.png`,new Uint8Array(await montage.arrayBuffer()));
await (await PresentationFile.exportPptx(deck)).save(OUT);
console.log(JSON.stringify({out:OUT,slides:deck.slides.items.length,preview:PREVIEW}));
