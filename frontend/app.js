const elements = {
  select: document.querySelector('#video-select'),
  player: document.querySelector('#video-player'),
  emptyVideo: document.querySelector('#video-empty'),
  upload: document.querySelector('#video-upload'),
  uploadZone: document.querySelector('#upload-zone'),
  calibration: document.querySelector('#calibration'),
  analyze: document.querySelector('#analyze-button'),
  error: document.querySelector('#error-message'),
  overlay: document.querySelector('#processing-overlay'),
  processingMessage: document.querySelector('#processing-message'),
  progressBar: document.querySelector('#progress-bar'),
  progressLabel: document.querySelector('#progress-label'),
  viewerLabel: document.querySelector('#viewer-label'),
  viewerMeta: document.querySelector('#viewer-meta'),
  emptyResults: document.querySelector('#empty-results'),
  resultContent: document.querySelector('#result-content'),
  resultActions: document.querySelector('#result-actions'),
  annotationGallery: document.querySelector('#annotation-gallery'),
  annotationGrid: document.querySelector('#annotation-grid'),
  processingEvidence: document.querySelector('#processing-evidence'),
  stageGrid: document.querySelector('#stage-grid'),
};

const palette = { grid: '#24313d', muted: '#71838d', teal: '#46d2bd', amber: '#efb868', panel: '#111820' };
let latestResult = null;

async function api(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    let message = 'The request could not be completed.';
    try { message = (await response.json()).detail || message; } catch (_) { /* no JSON */ }
    throw new Error(message);
  }
  return response.json();
}

async function loadVideos(selectedName) {
  const videos = await api('/api/videos');
  elements.select.innerHTML = videos.map((video) => `<option value="${escapeHtml(video.id)}">${escapeHtml(shortName(video.name))} · ${video.size_mb} MB</option>`).join('');
  if (!videos.length) elements.select.innerHTML = '<option value="">No videos found</option>';
  if (selectedName) elements.select.value = selectedName;
  updateVideo();
}

function shortName(name) {
  if (name.includes('mmc1')) return 'Sample experiment 01';
  if (name.includes('mmc2')) return 'Sample experiment 02';
  return name.replace(/^[a-f0-9]{8}-/, '');
}

function escapeHtml(value) {
  return String(value).replace(/[&<>'"]/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[char]));
}

function updateVideo() {
  const value = elements.select.value;
  if (!value) {
    elements.player.removeAttribute('src');
    elements.emptyVideo.hidden = false;
    return;
  }
  elements.player.src = `/api/videos/${encodeURIComponent(value)}`;
  elements.emptyVideo.hidden = true;
  elements.viewerLabel.textContent = shortName(value);
  elements.viewerMeta.textContent = 'Source footage · ready for analysis';
}

async function uploadFile(file) {
  if (!file) return;
  elements.error.textContent = '';
  elements.uploadZone.querySelector('strong').textContent = 'Uploading…';
  try {
    const body = new FormData();
    body.append('file', file);
    const video = await api('/api/upload', { method: 'POST', body });
    await loadVideos(video.id);
  } catch (error) {
    elements.error.textContent = error.message;
  } finally {
    elements.uploadZone.querySelector('strong').textContent = 'Drop a video here';
  }
}

async function startAnalysis() {
  if (!elements.select.value) return;
  elements.error.textContent = '';
  elements.analyze.disabled = true;
  setProgress(0, 'Submitting experiment');
  elements.overlay.hidden = false;
  try {
    const body = new FormData();
    body.append('video_name', elements.select.value);
    if (elements.calibration.value) body.append('mm_per_pixel', elements.calibration.value);
    const job = await api('/api/analyze', { method: 'POST', body });
    await pollJob(job.id);
  } catch (error) {
    elements.error.textContent = error.message;
    elements.overlay.hidden = true;
    elements.analyze.disabled = false;
  }
}

async function pollJob(jobId) {
  while (true) {
    await new Promise((resolve) => setTimeout(resolve, 650));
    const job = await api(`/api/jobs/${jobId}`);
    setProgress(job.progress, job.message);
    if (job.status === 'failed') throw new Error(job.message);
    if (job.status === 'complete') {
      latestResult = await api(job.result_url);
      // Keep the main player on the unmodified source footage.  Annotated
      // output is presented only as representative stills below the video.
      elements.player.src = `/api/videos/${encodeURIComponent(elements.select.value)}`;
      elements.viewerLabel.textContent = shortName(elements.select.value);
      elements.viewerMeta.textContent = `Original source video · ${latestResult.summary.resolution} · ${latestResult.summary.fps} fps`;
      renderAnnotationGallery(latestResult.annotation_frames || [], job.id);
      renderProcessingStages(latestResult.processing_stages || [], latestResult.annotation_frames || [], job.id);
      elements.csvLink = document.querySelector('#csv-link');
      elements.jsonLink = document.querySelector('#json-link');
      elements.csvLink.href = job.csv_url;
      elements.jsonLink.href = job.json_url;
      elements.overlay.hidden = true;
      elements.analyze.disabled = false;
      renderResults(latestResult);
      return;
    }
  }
}

function renderAnnotationGallery(frames, jobId) {
  elements.annotationGrid.innerHTML = frames.map((frame, index) => `
    <figure class="annotation-card">
      <button type="button" class="annotation-image-button" aria-label="Open annotated frame ${index + 1}">
        <img src="/api/results/${encodeURIComponent(jobId)}/${encodeURIComponent(frame.filename)}" alt="Annotated vapor plugs at ${Number(frame.time_s).toFixed(2)} seconds" loading="lazy" />
      </button>
      <figcaption><span>Frame ${frame.frame.toLocaleString()}</span><b>${Number(frame.time_s).toFixed(2)} s</b><small>${frame.vapor_plugs} proposed vapor plugs</small></figcaption>
    </figure>
  `).join('');
  elements.annotationGallery.hidden = frames.length === 0;
  elements.annotationGrid.querySelectorAll('.annotation-image-button').forEach((button) => {
    button.addEventListener('click', () => window.open(button.querySelector('img').src, '_blank', 'noopener'));
  });
}

function renderProcessingStages(stages, annotationFrames, jobId) {
  const items = [...stages];
  if (annotationFrames.length) {
    const example = annotationFrames[Math.floor(annotationFrames.length / 2)];
    items.push({
      filename: example.filename,
      title: 'Measured and tracked vapor plugs',
      description: 'Persistent regions are mapped back onto the original frame for measurement and tracking.',
    });
  }
  elements.stageGrid.innerHTML = items.map((stage, index) => `
    <figure class="stage-card">
      <img src="/api/results/${encodeURIComponent(jobId)}/${encodeURIComponent(stage.filename)}" alt="Processing stage ${index + 1}: ${escapeHtml(stage.title)}" loading="lazy" />
      <figcaption><span>Stage ${index + 1}</span><h4>${escapeHtml(stage.title)}</h4><p>${escapeHtml(stage.description)}</p></figcaption>
    </figure>
  `).join('');
  elements.processingEvidence.hidden = items.length === 0;
}

function setProgress(value, message) {
  const percent = Math.round((value || 0) * 100);
  elements.processingMessage.textContent = message;
  elements.progressBar.style.width = `${percent}%`;
  elements.progressLabel.textContent = `${percent}%`;
}

function renderResults(result) {
  const summary = result.summary;
  elements.emptyResults.hidden = true;
  elements.resultContent.hidden = false;
  elements.resultActions.hidden = false;
  document.querySelector('#metric-count').textContent = summary.median_bubbles_per_frame.toFixed(1);
  document.querySelector('#count-range').textContent = `persistent median · ${summary.p10_bubbles_per_frame}–${summary.p90_bubbles_per_frame} typical range · peak ${summary.max_bubbles_per_frame}`;
  const calibrated = summary.calibrated;
  document.querySelector('#metric-diameter').textContent = calibrated ? summary.mean_equivalent_diameter_mm.toFixed(2) : summary.mean_equivalent_diameter_px.toFixed(1);
  document.querySelector('#diameter-unit').textContent = calibrated ? 'equivalent mm' : 'equivalent pixels';
  document.querySelector('#metric-speed').textContent = calibrated ? summary.mean_speed_mm_s.toFixed(2) : summary.mean_speed_px_s.toFixed(1);
  document.querySelector('#speed-unit').textContent = calibrated ? 'millimetres / second' : 'pixels / second';
  document.querySelector('#metric-regime').textContent = summary.flow_regime;
  document.querySelector('#metric-slug').textContent = `${Math.round(summary.elongated_vapor_fraction * 100)}% elongated vapor plugs`;
  document.querySelector('#bubble-count').textContent = `${summary.mean_vapor_occupancy.toFixed(1)}%`;
  document.querySelector('#slug-count').textContent = `${summary.mean_liquid_occupancy.toFixed(1)}%`;
  document.querySelector('#reversal-count').textContent = summary.oscillation_reversals.toLocaleString();
  document.querySelector('#velocity-y-guide').innerHTML = calibrated
    ? '<b>Y axis</b> Velocity (millimetres/second)'
    : '<b>Y axis</b> Velocity (pixels/second)';
  document.querySelector('#motion-insight').textContent = `${summary.motion_interpretation} ${summary.oscillation_reversals} reversals were measured (${summary.reversal_rate_hz.toFixed(2)} per second).`;
  document.querySelector('#shape-insight').textContent = `${summary.shape_interpretation} Mean aspect ratio is ${summary.mean_aspect_ratio.toFixed(2)} and mean circularity is ${summary.mean_circularity.toFixed(2)}.`;
  document.querySelector('#validation-text').textContent = `Charts use a ${summary.smoothing_window_s.toFixed(2)}-second (${summary.smoothing_window_frames}-frame) median trend. Raw unsmoothed values remain in CSV/JSON. ${summary.caveat}`;
  const speedKey = calibrated ? 'smoothed_mean_speed_mm_s' : 'smoothed_mean_speed_px_s';
  const verticalKey = calibrated ? 'smoothed_vertical_velocity_mm_s' : 'smoothed_vertical_velocity_px_s';
  drawLineChart(document.querySelector('#velocity-chart'), result.series, [
    { key: speedKey, color: palette.teal },
    { key: verticalKey, color: palette.amber },
  ]);
  drawLineChart(document.querySelector('#shape-chart'), result.series, [
    { key: 'smoothed_mean_aspect_ratio', color: palette.teal },
    { key: 'smoothed_mean_circularity', color: palette.amber },
  ]);
  drawDonut(document.querySelector('#composition-chart'), summary.mean_vapor_occupancy, summary.mean_liquid_occupancy);
  document.querySelector('#results').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

function setupCanvas(canvas) {
  const ratio = window.devicePixelRatio || 1;
  const width = canvas.clientWidth || Number(canvas.getAttribute('width'));
  const height = Number(canvas.getAttribute('height'));
  canvas.width = width * ratio;
  canvas.height = height * ratio;
  const context = canvas.getContext('2d');
  context.scale(ratio, ratio);
  return { context, width, height };
}

function drawLineChart(canvas, rows, lines) {
  const { context: ctx, width, height } = setupCanvas(canvas);
  const pad = { left: 46, right: 14, top: 14, bottom: 30 };
  const values = lines.flatMap((line) => rows.map((row) => Number(row[line.key]) || 0));
  let min = Math.min(0, ...values), max = Math.max(...values, 1);
  if (max === min) max = min + 1;
  ctx.clearRect(0, 0, width, height);
  ctx.font = '11px Inter, system-ui';
  ctx.fillStyle = palette.muted;
  ctx.strokeStyle = palette.grid;
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i += 1) {
    const y = pad.top + ((height - pad.top - pad.bottom) * i) / 4;
    ctx.beginPath(); ctx.moveTo(pad.left, y); ctx.lineTo(width - pad.right, y); ctx.stroke();
    const value = max - ((max - min) * i) / 4;
    ctx.fillText(value.toFixed(value > 10 ? 0 : 1), 4, y + 4);
  }
  const graphWidth = width - pad.left - pad.right;
  const graphHeight = height - pad.top - pad.bottom;
  lines.forEach((line) => {
    ctx.beginPath(); ctx.strokeStyle = line.color; ctx.lineWidth = 1.7;
    rows.forEach((row, index) => {
      const x = pad.left + (index / Math.max(rows.length - 1, 1)) * graphWidth;
      const y = pad.top + (1 - ((Number(row[line.key]) || 0) - min) / (max - min)) * graphHeight;
      if (index === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
  });
  const duration = rows.length ? rows.at(-1).time_s : 0;
  ctx.fillStyle = palette.muted;
  ctx.fillText('0s', pad.left, height - 8);
  ctx.fillText(`${duration.toFixed(1)}s`, width - pad.right - 32, height - 8);
}

function drawDonut(canvas, vaporPercent, liquidPercent) {
  const { context: ctx, width, height } = setupCanvas(canvas);
  const total = Math.max(vaporPercent + liquidPercent, 1);
  const centerX = width / 2, centerY = height / 2, radius = Math.min(width, height) * .34;
  ctx.clearRect(0, 0, width, height);
  let angle = -Math.PI / 2;
  [[vaporPercent, palette.teal], [liquidPercent, palette.amber]].forEach(([value, color]) => {
    const end = angle + (value / total) * Math.PI * 2;
    ctx.beginPath(); ctx.strokeStyle = color; ctx.lineWidth = 18; ctx.arc(centerX, centerY, radius, angle, end); ctx.stroke(); angle = end;
  });
  ctx.fillStyle = '#edf3f5'; ctx.font = '600 24px Inter, system-ui'; ctx.textAlign = 'center'; ctx.fillText(`${Math.round((vaporPercent / total) * 100)}%`, centerX, centerY + 1);
  ctx.fillStyle = palette.muted; ctx.font = '10px Inter, system-ui'; ctx.fillText('VAPOR', centerX, centerY + 18);
}

elements.select.addEventListener('change', updateVideo);
elements.analyze.addEventListener('click', startAnalysis);
elements.upload.addEventListener('change', () => uploadFile(elements.upload.files[0]));
['dragenter', 'dragover'].forEach((eventName) => elements.uploadZone.addEventListener(eventName, (event) => { event.preventDefault(); elements.uploadZone.classList.add('dragging'); }));
['dragleave', 'drop'].forEach((eventName) => elements.uploadZone.addEventListener(eventName, (event) => { event.preventDefault(); elements.uploadZone.classList.remove('dragging'); }));
elements.uploadZone.addEventListener('drop', (event) => uploadFile(event.dataTransfer.files[0]));
window.addEventListener('resize', () => { if (latestResult) renderResults(latestResult); });

loadVideos().catch((error) => { elements.error.textContent = error.message; });

