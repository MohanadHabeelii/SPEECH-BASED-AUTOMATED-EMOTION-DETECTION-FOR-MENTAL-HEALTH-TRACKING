// app/static/js/main.js

document.addEventListener('DOMContentLoaded', () => {
  console.log("main.js loaded");

  //
  // 0) GLOBAL NODES + HELPERS
  //
  const adviceEl     = document.getElementById('advice');
  const liveResultEl = document.getElementById('liveResult');
  const faceImg      = document.getElementById('emotion-face');
  const urls         = window.emotionFaces || {};

  // ← cache the confidence meter elements
  const confFill     = document.getElementById('confidenceFill');
  const confValue    = document.getElementById('confidenceValue');

  const adviceMap = {
    'Happy': 'Great to see you happy! Keep up activities that boost your mood—like walking, socializing, or journaling your gratitude.',
    'Calm':  'You seem calm. Continue mindfulness practices—such as deep breathing or meditation—to maintain this balance.',
    'Sad':   'It’s okay to feel sad sometimes. Try talking with a friend, listening to uplifting music, or doing a favorite hobby.',
    'Angry': 'Feeling angry? Take a short walk, count to ten, or practice progressive muscle relaxation to help cool down.'
  };
  function applyAdvice(emotion) {
    if (!adviceEl) return;
    adviceEl.textContent = adviceMap[emotion] || '';
  }

  //
  // 1) FILE UPLOAD DETECTION
  //
  const uploadForm   = document.getElementById('uploadForm');
  const audioFileIn  = document.getElementById('audioFile');
  const uploadResult = document.getElementById('uploadResult');

  if (uploadForm && audioFileIn && uploadResult) {
    uploadForm.addEventListener('submit', async e => {
      e.preventDefault();
      // indicate loading
      uploadResult.textContent = 'Detecting…';
      liveResultEl.textContent = 'Detecting…';
      applyAdvice('');  // clear

      // require file
      if (!audioFileIn.files[0]) {
        uploadResult.textContent = 'Please choose a file.';
        liveResultEl.textContent = '–– No data ––';
        return;
      }

      const file = audioFileIn.files[0];
      const form = new FormData();
      form.append('audio', file, file.name);

      try {
        const res  = await fetch('/predict', { method:'POST', body: form });
        const data = await res.json();

        if (!res.ok || data.error) {
          const err = data.error || `Error ${res.status}`;
          uploadResult.textContent = err;
          liveResultEl.textContent = err;
          return;
        }

        // 1A) update small card
        uploadResult.innerHTML = `
          <strong>${data.emotion}</strong>
          (${(data.confidence*100).toFixed(1)}%)
        `;

        // 1B) mirror into big section
        liveResultEl.innerHTML = `
          <strong>${data.emotion}</strong>
          (${(data.confidence*100).toFixed(1)}%)
        `;
        faceImg.src = urls[data.emotion] || urls['Calm'];
        applyAdvice(data.emotion);

        // ← update the confidence meter
        const pct = (data.confidence * 100).toFixed(1) + '%';
        confFill.style.width   = pct;
        confValue.textContent  = pct;

      } catch (err) {
        console.error("Upload error:", err);
        uploadResult.textContent = "Error detecting emotion.";
        liveResultEl.textContent = "Error detecting emotion.";
      }
    });
  }

  //
  // 2) RECORD → DETECT (WAV in‐browser)
  //
  const recordBtn     = document.getElementById('recordBtn');
  const stopRecordBtn = document.getElementById('stopRecordBtn');
  const detectBtn     = document.getElementById('detectBtn');
  const resetBtn      = document.getElementById('resetBtn');
  const waveform      = document.getElementById('waveform');
  const playback      = document.getElementById('playback');

  if (!recordBtn || !stopRecordBtn || !detectBtn || !resetBtn ||
      !waveform   || !playback     || !liveResultEl || !faceImg) {
    console.warn("main.js: missing UI elements, skipping record/detect logic.");
    return;
  }

  let audioCtx, analyser, dataArray, bufferLength;
  let recorderNode, mediaStreamSource;
  let rawChunks = [];

  function setButtons({ recording, recorded }) {
    recordBtn.disabled     = recording;
    stopRecordBtn.disabled = !recording;
    detectBtn.disabled     = recording || !recorded;
    resetBtn.disabled      = recording || !recorded;
  }

  // ─── WAV ENCODER ────────────────────────────────────────────────────────────
  function writeString(view, offset, str) {
    for (let i = 0; i < str.length; i++) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  }
  function floatTo16BitPCM(view, offset, input) {
    for (let i = 0; i < input.length; i++, offset += 2) {
      let s = Math.max(-1, Math.min(1, input[i]));
      view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
    }
  }
  function encodeWAV(samples, sampleRate) {
    const buffer = new ArrayBuffer(44 + samples.length * 2);
    const view   = new DataView(buffer);
    writeString(view,  0, 'RIFF');
    view.setUint32(4,  36 + samples.length * 2, true);
    writeString(view,  8, 'WAVE');
    writeString(view, 12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1,  true);
    view.setUint16(22, 1,  true);
    view.setUint32(24, sampleRate,       true);
    view.setUint32(28, sampleRate * 2,   true);
    view.setUint16(32, 2,                true);
    view.setUint16(34, 16,               true);
    writeString(view, 36, 'data');
    view.setUint32(40, samples.length*2, true);
    floatTo16BitPCM(view, 44, samples);
    return new Blob([view], { type: 'audio/wav' });
  }
  // ────────────────────────────────────────────────────────────────────────────

  // DRAW live waveform
  const wCtx = waveform.getContext('2d');
  function drawWave() {
    if (!analyser) return;
    requestAnimationFrame(drawWave);
    analyser.getByteTimeDomainData(dataArray);
    wCtx.fillStyle = '#fafafa';
    wCtx.fillRect(0, 0, waveform.width, waveform.height);
    wCtx.lineWidth   = 2;
    wCtx.strokeStyle = '#007bff';
    wCtx.beginPath();
    const sliceW = waveform.width / bufferLength;
    let x = 0;
    for (let i = 0; i < bufferLength; i++) {
      const v = dataArray[i] / 128.0;
      const y = (v * waveform.height) / 2;
      i===0 ? wCtx.moveTo(x,y) : wCtx.lineTo(x,y);
      x += sliceW;
    }
    wCtx.lineTo(waveform.width, waveform.height/2);
    wCtx.stroke();
  }

  // ─── RECORD HANDLERS ────────────────────────────────────────────────────────
  recordBtn.addEventListener('click', async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      audioCtx       = new (window.AudioContext||window.webkitAudioContext)();
      analyser       = audioCtx.createAnalyser();
      analyser.fftSize   = 2048;
      bufferLength   = analyser.fftSize;
      dataArray      = new Uint8Array(bufferLength);
      mediaStreamSource = audioCtx.createMediaStreamSource(stream);
      mediaStreamSource.connect(analyser);
      waveform.style.display = 'block';
      drawWave();

      rawChunks    = [];
      recorderNode = audioCtx.createScriptProcessor(4096, 1, 1);
      recorderNode.onaudioprocess = e => {
        rawChunks.push(new Float32Array(e.inputBuffer.getChannelData(0)));
      };
      mediaStreamSource.connect(recorderNode);
      recorderNode.connect(audioCtx.destination);

      liveResultEl.textContent = 'Recording…';
      applyAdvice('');
      playback.style.display   = 'none';
      setButtons({ recording:true, recorded:false });
    } catch (err) {
      console.error("Recording error:", err);
      liveResultEl.textContent = "Unable to access mic.";
    }
  });

  stopRecordBtn.addEventListener('click', () => {
    if (!audioCtx) return;
    recorderNode.disconnect();
    mediaStreamSource.disconnect();
    audioCtx.close();

    // flatten Float32Arrays
    const totalLen = rawChunks.reduce((sum,a)=>sum+a.length,0);
    const samples  = new Float32Array(totalLen);
    let offset = 0;
    for (const chunk of rawChunks) {
      samples.set(chunk, offset);
      offset += chunk.length;
    }

    // encode + playback
    const wavBlob = encodeWAV(samples, audioCtx.sampleRate);
    const url     = URL.createObjectURL(wavBlob);
    playback.src   = url;
    playback.style.display = 'block';

    liveResultEl.textContent = '–– No data ––';
    setButtons({ recording:false, recorded:true });
  });

  detectBtn.addEventListener('click', async () => {
    if (!playback.src) return;
    detectBtn.disabled       = true;
    liveResultEl.textContent = 'Detecting…';
    applyAdvice('');

    try {
      const resp      = await fetch(playback.src);
      const audioBlob = await resp.blob();
      const form      = new FormData();
      form.append('audio', audioBlob, 'snippet.wav');

      const res  = await fetch('/predict',{ method:'POST', body:form });
      const data = await res.json();
      if (!res.ok || data.error) {
        const err = data.error||'Error detecting.';
        liveResultEl.textContent = err;
      } else {
        liveResultEl.innerHTML = `
          <strong>${data.emotion}</strong>
          (${(data.confidence*100).toFixed(1)}%)
        `;
        faceImg.src = urls[data.emotion] || urls['Calm'];
        applyAdvice(data.emotion);

        // ← update the confidence meter here as well
        const pct = (data.confidence * 100).toFixed(1) + '%';
        confFill.style.width   = pct;
        confValue.textContent  = pct;
      }
    } catch(err) {
      console.error("Detect error:", err);
      liveResultEl.textContent = 'Error detecting.';
    } finally {
      detectBtn.disabled = false;
    }
  });

  resetBtn.addEventListener('click', () => {
    waveform.style.display = 'none';
    playback.style.display = 'none';
    liveResultEl.textContent = '–– No data ––';
    applyAdvice('');
    faceImg.src = urls['Calm'];
    playback.removeAttribute('src');
    setButtons({ recording:false, recorded:false });
  });

  // INITIALIZE
  waveform.style.display = 'none';
  playback.style.display = 'none';
  setButtons({ recording:false, recorded:false });
});
