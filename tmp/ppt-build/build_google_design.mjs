import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const runtime='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const {Presentation,PresentationFile}=await import(pathToFileURL(runtime).href);
const root='D:/BTP_Project';
const out=`${root}/outputs/BTP_end_term_google_design.pptx`;
const preview=`${root}/tmp/ppt-build/google-design-render`;
const assets={
 logo:await fs.readFile(`${root}/tmp/ppt-template-package/unzipped/ppt/media/image1.png`),
 php:await fs.readFile(`${root}/tmp/ppt-template-package/unzipped/ppt/media/image4.jpeg`),
 original:await fs.readFile(`${root}/artifacts/raw_f364.png`),
 annotated:await fs.readFile(`${root}/artifacts/results/4a6d27d4db2e/annotation_frame_000201.jpg`),
};
const C={dark:'#485A72',blue:'#7EA6C9',pale:'#DCE9F5',pale2:'#EEF4F9',beige:'#F5E3BB',gray:'#E6E6E6',ink:'#111111',white:'#FFFFFF'};
const SERIF='Times New Roman';
const deck=Presentation.create({slideSize:{width:1280,height:720}});
function shape(s,x,y,w,h,fill=C.white,line=C.dark){return s.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:line,width:1}})}
function text(s,t,x,y,w,h,size=18,color=C.ink,o={}){const z=s.shapes.add({geometry:'textbox',name:o.name||'Body text',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});z.text=t;z.text.style={fontSize:`${size}pt`,typeface:SERIF,color,bold:!!o.bold,italic:!!o.italic,underline:o.underline?'sng':undefined,alignment:o.align||'left',verticalAlignment:o.valign||'middle',autoFit:'shrinkText',wrap:'square',insets:o.insets??4};return z}
function img(s,b,type,x,y,w,h,alt,fit='contain'){return s.images.add({blob:b,contentType:type,alt,fit,position:{left:x,top:y,width:w,height:h}})}
function footer(s,n){shape(s,70,655,1140,34,C.dark,C.dark);text(s,'Department of Mechanical Engineering',82,657,420,28,12,C.white,{italic:true,bold:true});text(s,String(n),600,657,70,28,12,C.white,{align:'center'});text(s,'IIT Patna',1050,657,130,28,12,C.white,{italic:true,bold:true,align:'right'});img(s,assets.logo,'image/png',1185,645,50,50,'IIT Patna logo');}
function header(s,title,n){s.background.fill=C.white;shape(s,70,45,170,32,C.dark,C.dark);shape(s,260,45,760,32,C.dark,C.dark);shape(s,1040,45,170,32,C.dark,C.dark);text(s,title,270,42,740,38,24,C.white,{bold:true,underline:true,align:'center',name:'Title'});footer(s,n);}
function panel(s,x,y,w,h,title,body,fill=C.pale){shape(s,x,y,w,h,fill,C.dark);text(s,title,x+14,y+8,w-28,32,18,C.ink,{bold:true});text(s,body,x+18,y+46,w-36,h-56,16,C.ink);}
function notes(s,source){s.speakerNotes.text=`Sources\n${source}`;}

// 1 cover
{
 const s=deck.slides.add();s.background.fill=C.white;
 text(s,'BTP End Term Presentation',365,55,550,38,18,C.dark,{italic:true,bold:true,align:'center'});
 shape(s,0,135,1280,105,C.pale,C.pale);
 text(s,'IMAGE-BASED ANALYSIS OF TWO-PHASE\nFLOW DYNAMICS IN A PULSATING HEAT PIPE',175,145,930,84,28,C.dark,{italic:true,bold:true,align:'center',name:'Title'});
 text(s,'Under the supervision of:\nSubrata Kumar\n\nDept. of ME, IIT Patna',90,370,350,120,16,C.ink,{bold:true});
 text(s,'Presented by:\nAditya Tukaram Satpute\nKshitij Vinay Vasule',840,370,350,105,16,C.ink,{bold:true,align:'center'});
 img(s,assets.logo,'image/png',545,330,190,155,'IIT Patna logo');
 text(s,'Department of Mechanical Engineering\nIndian Institute of Technology, Patna',380,535,520,60,15,'#2F75B5',{align:'center'});
 notes(s,'Anand Kumar thesis supplied by the user.');
}

// 2 PHP
{
 const s=deck.slides.add();header(s,'Working Principle of a Pulsating Heat Pipe',2);
 img(s,assets.php,'image/jpeg',85,120,470,480,'U-shaped pulsating heat pipe schematic');
 panel(s,590,115,575,105,'1. Evaporator','Liquid absorbs heat and vapour plugs grow.',C.pale);
 panel(s,590,235,575,105,'2. Expansion','Growing vapour plugs push neighbouring liquid slugs.',C.beige);
 panel(s,590,355,575,105,'3. Oscillation','Pressure differences drive alternating plug–slug motion.',C.pale);
 panel(s,590,475,575,105,'4. Condenser','Heat is rejected and vapour condenses.',C.gray);
 notes(s,'Anand Kumar thesis, Chapter 1 and Figure 2.2.');
}

// 3 research gap
{
 const s=deck.slides.add();header(s,'Research Gap and Project Objective',3);
 panel(s,80,120,520,420,'Measured by conventional instruments','• T-type thermocouples — wall temperature\n\n• Honeywell AP122 — pressure\n\n• Rotameter — cooling-water flow\n\n• NI cDAQ + LabVIEW — data logging',C.pale);
 panel(s,630,120,570,420,'Not measured automatically','• Vapour-plug count\n\n• Interface position\n\n• Plug size and shape\n\n• Motion and oscillation',C.beige);
 shape(s,155,565,970,58,C.dark,C.dark);text(s,'Objective: automatic, repeatable bubble detection from visualization videos',175,572,930,42,18,C.white,{bold:true,align:'center'});
 notes(s,'Anand Kumar thesis, Table 2.1 and experimental setup section.');
}

// 4 timeline
{
 const s=deck.slides.add();header(s,'Project Progress and Remaining Work',4);
 const items=[['01','Literature review','DONE'],['02','Video profiling','DONE'],['03','Tube ROI','DONE'],['04','Bubble detection','CURRENT'],['05','Tracking','NEXT'],['06','Slug–plug analysis','FUTURE']];
 items.forEach((d,i)=>{const x=72+i*198;shape(s,x,175,170,245,i%2?C.pale:C.beige,C.dark);text(s,d[0],x+15,190,140,45,26,C.dark,{bold:true,align:'center'});text(s,d[1],x+14,255,142,80,18,C.ink,{bold:true,align:'center'});shape(s,x+25,355,120,35,C.dark,C.dark);text(s,d[2],x+25,355,120,35,12,C.white,{bold:true,align:'center'});});
 text(s,'Current scope: validated bubble detection from flow-visualization videos',140,500,1000,50,21,C.dark,{italic:true,bold:true,align:'center'});
 notes(s,'Project plan prepared for this BTP.');
}

// 5 source video
{
 const s=deck.slides.add();header(s,'Source Video and Analysis Boundary',5);
 img(s,assets.original,'image/png',80,125,690,410,'Original experimental video frame','cover');
 panel(s,800,125,380,150,'Video profile','1280 × 720\n30 fps\n13.43 s\n403 frames',C.pale);
 panel(s,800,295,380,105,'Focus','Transparent U-shaped tube',C.beige);
 panel(s,800,420,380,115,'Ignore','Clamps, background and apparatus',C.gray);
 text(s,'Tube-constrained analysis prevents detections outside the physical flow path.',145,575,990,38,18,C.dark,{bold:true,align:'center'});
 notes(s,'Project video metadata: artifacts/profiles/metadata.json.');
}

// 6 comparison
{
 const s=deck.slides.add();header(s,'Original Video and Prototype Annotations',6);
 shape(s,70,120,550,430,C.pale,C.dark);shape(s,660,120,550,430,C.beige,C.dark);
 text(s,'ORIGINAL VIDEO',85,132,520,30,18,C.dark,{bold:true,align:'center'});text(s,'PROTOTYPE ANNOTATIONS',675,132,520,30,18,C.dark,{bold:true,align:'center'});
 img(s,assets.original,'image/png',90,175,510,330,'Original video frame','cover');img(s,assets.annotated,'image/jpeg',680,175,510,330,'Annotated frame','cover');
 text(s,'Prototype annotations still require expert-labelled validation.',160,575,960,38,18,C.dark,{italic:true,bold:true,align:'center'});
 notes(s,'Original and annotated project videos.');
}

// 7 workflow
{
 const s=deck.slides.add();header(s,'Bubble-Detection Workflow',7);
 const stages=[['1','Video input','OpenCV VideoCapture'],['2','Tube ROI','OpenCV mask'],['3','Pre-process','OpenCV grayscale + median'],['4','Time–tube map','NumPy matrix'],['5','Robust score','NumPy median / MAD'],['6','Persistence','SciPy morphology'],['7','Associate plugs','Hungarian matching'],['8','Annotations','OpenCV drawing']];
 stages.forEach((d,i)=>{const r=i<4?0:1,c=i%4,x=75+c*295,y=145+r*210;shape(s,x,y,250,145,i%2?C.pale:C.beige,C.dark);text(s,d[0],x+15,y+10,40,32,20,C.dark,{bold:true,align:'center'});text(s,d[1],x+58,y+10,175,32,17,C.ink,{bold:true});text(s,d[2],x+18,y+60,214,55,14,C.ink,{align:'center'});});
 shape(s,260,565,760,48,C.dark,C.dark);text(s,'Constraint: accept candidates only inside the tube path',275,570,730,36,17,C.white,{bold:true,align:'center'});
 notes(s,'Project implementation: app/tube_analyzer.py.');
}

// 8 stages explanation
{
 const s=deck.slides.add();header(s,'Intermediate Bubble-Detection Stages',8);
 panel(s,75,120,550,205,'1. Tube ROI and exclusions','Trace the tube centreline once. Sample only pixels along the path and invalidate clamp-covered sections.\n\nOpenCV: polylines and binary masks',C.pale);
 panel(s,655,120,550,205,'2. Time–tube intensity map','Convert each frame to grayscale, median-filter it, unwrap the tube into a 1D signal and stack signals over time.\n\nOpenCV + NumPy',C.beige);
 panel(s,75,350,550,205,'3. Robust candidate scoring','Compare each position with its temporal median, normalize using median absolute deviation and apply one video-level threshold.\n\nNumPy + SciPy',C.beige);
 panel(s,655,350,550,205,'4. Persistence and extraction','Remove short-lived speckles, convert continuous retained runs into plugs and associate them across frames.\n\nSciPy + Hungarian matching',C.pale);
 notes(s,'Project implementation: app/tube_analyzer.py.');
}

// 9 measurements
{
 const s=deck.slides.add();header(s,'Measurements from Detected Vapour Plugs',9);
 const m=[['COUNT','Number of plugs'],['LENGTH L','Axial extent'],['EQ. DIAMETER','Dₑq = √(4A/π)'],['ASPECT RATIO','L / tube diameter'],['CIRCULARITY','4πA / P²'],['OCCUPANCY','Vapour length / tube length']];
 m.forEach((d,i)=>{const c=i%3,r=Math.floor(i/3),x=75+c*395,y=140+r*205;panel(s,x,y,360,165,d[0],d[1],i%2?C.pale:C.beige);});
 text(s,'All lengths remain in pixels until a physical scale is calibrated.',180,570,920,35,17,C.dark,{italic:true,bold:true,align:'center'});
 notes(s,'Measurement definitions used in the project.');
}

// 10 targets
{
 const s=deck.slides.add();header(s,'End-of-Project Targets',10);
 panel(s,75,140,350,410,'NOW — Validated detection','• Correct plug masks\n\n• Stable frame-wise count',C.pale);
 panel(s,465,140,350,410,'NEXT — Bubble kinematics','• Persistent trajectories\n\n• Velocity and direction\n\n• Oscillation amplitude',C.beige);
 panel(s,855,140,350,410,'FINAL — Slug–plug behaviour','• Lengths and spacing\n\n• Coalescence and breakup\n\n• Flow-regime comparison',C.gray);
 text(s,'Final objective: quantify vapour-plug motion and slug–plug characteristics.',165,585,950,34,18,C.dark,{bold:true,align:'center'});
 notes(s,'Project objective aligned with Anand Kumar thesis flow-visualization context.');
}

// 11 models
{
 const s=deck.slides.add();header(s,'Current Method and Planned Models',11);
 panel(s,80,120,520,430,'Current pipeline','OpenCV\nROI, filtering and contours\n\nSciPy\nTemporal persistence filtering\n\nHungarian matching\nFrame association',C.pale);
 panel(s,630,120,570,430,'Planned after expert labels','SAM 2\nAssisted mask labelling\n\nYOLO11-seg\nTrainable plug segmentation\n\nByteTrack / BoT-SORT\nPersistent trajectories',C.beige);
 text(s,'Deep learning starts after representative, expert-verified masks are available.',170,580,940,38,18,C.dark,{italic:true,bold:true,align:'center'});
 notes(s,'Project software stack and planned model development.');
}

// 12 thank you
{
 const s=deck.slides.add();s.background.fill=C.white;
 shape(s,0,0,1280,150,C.dark,C.dark);shape(s,0,570,1280,150,C.dark,C.dark);
 text(s,'THANK YOU',260,225,760,85,46,C.dark,{italic:true,bold:true,align:'center',name:'Title'});
 text(s,'Questions and Discussion',350,320,580,55,24,C.ink,{align:'center'});
 img(s,assets.logo,'image/png',550,400,180,135,'IIT Patna logo');
 text(s,'Department of Mechanical Engineering · IIT Patna',300,610,680,40,17,C.white,{italic:true,bold:true,align:'center'});
 notes(s,'No additional source.');
}

await fs.mkdir(path.dirname(out),{recursive:true});await fs.mkdir(preview,{recursive:true});
for(const [i,s] of deck.slides.items.entries()){const b=await deck.export({slide:s,format:'png',scale:1});await fs.writeFile(`${preview}/slide-${String(i+1).padStart(2,'0')}.png`,new Uint8Array(await b.arrayBuffer()));}
const m=await deck.export({format:'png',montage:true});await fs.writeFile(`${preview}/montage.png`,new Uint8Array(await m.arrayBuffer()));
await (await PresentationFile.exportPptx(deck)).save(out);
console.log(JSON.stringify({out,slides:deck.slides.items.length,preview}));
