"""Word timings with local Whisper (faster-whisper small.en, MIT) -> data/words.json [{w, line, s, e}].

  scripts/py scripts/words.py <project>                       after voice.py (uses data/narration.wav + data/lines.json)
  scripts/py scripts/words.py <project> --audio my_vo.m4a      YOUR OWN recording: becomes data/narration.wav, and the
                                                               line times (data/lines.json) are rebuilt from what you said

The words keep the SCRIPT's spelling with the times Whisper heard. Words Whisper heard differently ("7" vs "seven")
or missed share the time between their matched neighbours, by length. Also writes data/words.txt to eyeball.

No Whisper (not installed, or its model can't download)? After voice.py the line times are exact anyway, so each
line's words are spread inside it by length, with pauses at commas and full stops (within ~0.1-0.2 s of the speech).
"""
import argparse, json, re, subprocess, unicodedata, math
from difflib import SequenceMatcher
from pathlib import Path

norm = lambda w: ''.join(c for c in unicodedata.normalize('NFC',w.casefold()) if c.isalnum() or unicodedata.category(c).startswith('M'))


def align(script_words, heard, t0, t1, *, normalize_numbers=False, statuses=None):
    """script_words: [str]; heard: [(word, s, e)] → [(s, e)] per script word, inside [t0, t1]"""
    a = [norm(w) for w in script_words]; b = [norm(h[0]) for h in heard]
    times = [None] * len(a)
    for blk in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size): times[blk.a + k] = (heard[blk.b + k][1], heard[blk.b + k][2])
    if normalize_numbers:
        from numeric_alignment import observed
        found, verified=observed(script_words,heard,norm)
        times=[found.get(i) for i in range(len(a))]
        if statuses is not None: statuses.update(verified)
    # fill gaps between matched neighbours, split by word length
    i = 0
    while i < len(a):
        if times[i] is not None: i += 1; continue
        j = i
        while j < len(a) and times[j] is None: j += 1
        lo = times[i - 1][1] if i > 0 else t0; hi = times[j][0] if j < len(a) else t1
        if hi <= lo: hi = lo + 0.05 * (j - i)
        L = [max(1, len(a[k])) for k in range(i, j)]; tot = sum(L); c = lo
        for k, l in zip(range(i, j), L): d = (hi - lo) * l / tot; times[k] = (c, c + d * 0.9); c += d
        i = j
    if not math.isfinite(t0) or not math.isfinite(t1) or t1<=t0:
        raise ValueError("Invalid audio alignment window")
    previous=t0
    bounded=[]
    for s,e in times:
        s=max(previous,min(t1,s))
        e=max(s,min(t1,e))
        bounded.append((s,e)); previous=e
    return bounded


def inline_fallback(P, S):
    L = json.loads((P / 'data/lines.json').read_text())['lines']; words = []
    for i, ln in enumerate(S['lines']):
        toks = [w for w in ln['text'].split() if norm(w)]
        wts = [len(norm(w)) + 2.5 + (2.5 if w.endswith(',') else 4.5 if re.search(r'[.?!]$', w) and k < len(toks) - 1 else 0) for k, w in enumerate(toks)]
        lo, hi = L[i]['start'], L[i]['end']; c = lo; tot = sum(wts)
        for w, wt in zip(toks, wts):
            d = (hi - lo) * wt / tot; speak = d - (hi - lo) * (wt - len(norm(w)) - 2.5) / tot
            words.append({'w': w, 'line': i, 's': round(c, 3), 'e': round(c + speak * 0.92, 3), 'alignment': 'estimated'}); c += d
    from episode_schema import save
    save(P / 'data/words.json',words)
    (P / 'data/words.txt').write_text('\n'.join(f"{w['s']:7.2f} {w['e']:7.2f}  L{w['line']:<2d} {w['w']}" for w in words))
    print(f'data/words.json: {len(words)} words (spread inside the voice line times)')


def retry_line(script_words, heard, start, end, previous):
    """Accept a second transcription only if it verifies more exact words.
    Returned statuses come from the actual recognizer, not guessed timing.
    """
    statuses={}
    times=align(script_words,heard,start,end,normalize_numbers=True,statuses=statuses)
    verified=lambda x:sum(v in ("matched","normalized") for v in x)
    if verified(statuses.values())<=verified(previous):return None
    return times,statuses

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('project'); ap.add_argument('--audio'); ap.add_argument('--model', default='small.en'); ap.add_argument('--retry-lines',action='store_true'); ap.add_argument('--offline',action='store_true'); a = ap.parse_args()
    P = Path(a.project); S = json.loads((P / 'script.json').read_text(encoding='utf-8'))
    if not S.get('lines') or any(not any(norm(w) for w in ln['text'].split()) for ln in S['lines']):
        raise SystemExit('Every script line must contain spoken words')
    (P / 'data').mkdir(exist_ok=True)
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(a.model, device='cpu', compute_type='int8', local_files_only=a.offline)
    except Exception as e:
        if a.offline or a.audio or not (P / 'data/lines.json').exists():
            raise SystemExit(f'Whisper is needed for your own recording and could not load: {e}')
        print(f'Whisper unavailable ({type(e).__name__}); spreading words inside the exact line times instead')
        return inline_fallback(P, S)
    if a.audio:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.audio, '-ac', '1', '-ar', '24000', str(P / 'data/narration.wav')], check=True)
    segs, _ = model.transcribe(str(P / 'data/narration.wav'), word_timestamps=True, vad_filter=False)
    heard = [(w.word.strip(), w.start + 0.04, w.end) for s in segs for w in s.words]   # Whisper starts run a little early
    if a.audio and not heard: raise ValueError("No speech detected in recording")
    toks = [(w, i) for i, ln in enumerate(S['lines']) for w in ln['text'].split() if norm(w)]
    dur_audio = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(P / 'data/narration.wav')], capture_output=True, text=True, check=True).stdout)
    episode=P/"growth_v2/episode.json"
    normalize=episode.exists() and json.loads(episode.read_text(encoding="utf-8")).get("visual_standard") in ("flat_v2_3_3","flat_v2_3_4","flat_v2_3_5","flat_v2_3_6","flat_v2_3_7","flat_v2_3_8","flat_v2_3_9")
    statuses={}
    times = align([w for w, _ in toks], heard, 0.0, dur_audio,normalize_numbers=normalize,statuses=statuses)
    if a.retry_lines and normalize and not a.audio and (P/'data/lines.json').exists():
        import numpy as np
        from scipy.io import wavfile
        rate,wav=wavfile.read(P/'data/narration.wav')
        if wav.ndim!=1:raise ValueError("Expected mono line retry audio")
        # Whisper numpy input is 16 kHz; resample the exact existing audio.
        from scipy.signal import resample_poly
        for i,ln in enumerate(json.loads((P/'data/lines.json').read_text())['lines']):
            ids=[j for j,(_,line) in enumerate(toks) if line==i]
            if not ids or all(statuses.get(j) in ("matched","normalized") for j in ids):continue
            lo,hi=ln['start'],ln['end']
            clip=wav[round(lo*rate):round(hi*rate)].astype(np.float32)
            if np.issubdtype(wav.dtype,np.integer):clip/=float(np.iinfo(wav.dtype).max)
            clip=resample_poly(clip,16000,rate).astype(np.float32)
            segs,_=model.transcribe(clip,word_timestamps=True,vad_filter=False,condition_on_previous_text=False)
            observed=[(w.word.strip(),w.start+lo,w.end+lo) for seg in segs for w in seg.words]
            fixed=retry_line([toks[j][0] for j in ids],observed,lo,hi,[statuses.get(j,'estimated') for j in ids])
            if fixed:
                new,verified=fixed
                for k,j in enumerate(ids):
                    times[j]=new[k];statuses[j]=verified.get(k,'estimated')
    matched = {blk.a+k for blk in SequenceMatcher(None,[norm(w) for w,_ in toks],[norm(h[0]) for h in heard],autojunk=False).get_matching_blocks() for k in range(blk.size)}
    words = [{'w': w, 'line': i, 's': round(s, 3), 'e': round(e, 3), 'alignment': statuses.get(j,'estimated') if normalize else 'matched' if j in matched else 'estimated'} for j,((w, i), (s, e)) in enumerate(zip(toks, times))]
    if a.audio or not (P / 'data/lines.json').exists():
        lines = []
        for i, ln in enumerate(S['lines']):
            ws = [w for w in words if w['line'] == i]; lines.append({'i': i, 'text': ln['text'], 'start': ws[0]['s'], 'end': ws[-1]['e']})
        (P / 'data/lines.json').write_text(json.dumps({'duration': round(dur_audio, 3), 'lines': lines}, indent=1))
    else:   # keep every word inside its line's exact TTS window
        L = json.loads((P / 'data/lines.json').read_text())['lines']
        for w in words: lo, hi = L[w['line']]['start'], L[w['line']]['end']; w['s'] = round(min(max(w['s'], lo), hi), 3); w['e'] = round(min(max(w['e'], w['s']), hi), 3)
    from episode_schema import save
    save(P / 'data/words.json',words)
    (P / 'data/words.txt').write_text('\n'.join(f"{w['s']:7.2f} {w['e']:7.2f}  L{w['line']:<2d} {w['w']}" for w in words))
    print(f'data/words.json: {len(words)} words (Whisper heard {len(heard)})')


if __name__ == '__main__':
    main()
