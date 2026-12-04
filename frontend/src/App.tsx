import { useEffect, useMemo, useRef, useState } from 'react';
import { api, type MediaAsset, type Project, type Scene } from './api';

type SpeechWindow = Window & { SpeechSynthesisUtterance?: typeof SpeechSynthesisUtterance; speechSynthesis?: SpeechSynthesis };
const newScene = (position: number): Partial<Scene> => ({ position, title: `Scene ${position + 1}`, narration: '', visual_description: '', camera_direction: '', duration: 5, overlay: '', transition: 'cut', media_path: null });

export default function App() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [project, setProject] = useState<Project | null>(null);
  const [scenes, setScenes] = useState<Scene[]>([]);
  const [assets, setAssets] = useState<MediaAsset[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [aspect, setAspect] = useState('16:9');
  const [topic, setTopic] = useState('');
  const [script, setScript] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const selected = useMemo(() => scenes.find(scene => scene.id === selectedId) ?? scenes[0] ?? null, [scenes, selectedId]);
  const duration = scenes.reduce((sum, scene) => sum + scene.duration, 0);

  const refresh = async () => {
    try {
      const list = await api.projects(); setProjects(list);
      if (!project && list.length) setProject(list[0]);
      setAssets(await api.media());
    } catch (error) { setNotice((error as Error).message); }
  };
  useEffect(() => { void refresh(); }, []);
  useEffect(() => {
    if (!project) { setScenes([]); return; }
    setAspect(project.aspect_ratio || '16:9'); setTopic(project.topic || '');
    void api.scenes(project.id).then(result => { setScenes(result); setSelectedId(result[0]?.id ?? null); }).catch(error => setNotice(error.message));
  }, [project?.id]);

  const createProject = async () => {
    try { const created = await api.createProject({ title: 'Untitled film', topic, format: 'youtube', aspect_ratio: aspect }); setProjects(current => [created, ...current]); setProject(created); setNotice('Project created. Add scenes or upload media.'); }
    catch (error) { setNotice((error as Error).message); }
  };
  const addScene = async () => {
    if (!project) { setNotice('Create or select a project first.'); return; }
    try { const scene = await api.createScene(project.id, newScene(scenes.length)); setScenes(current => [...current, scene]); setSelectedId(scene.id); }
    catch (error) { setNotice((error as Error).message); }
  };
  const patchScene = async (patch: Partial<Scene>) => {
    if (!selected) return;
    const updated = { ...selected, ...patch };
    setScenes(current => current.map(scene => scene.id === selected.id ? updated : scene));
    try { await api.updateScene(selected.id, updated); } catch (error) { setNotice((error as Error).message); }
  };
  const uploadFiles = async (files: FileList | File[]) => {
    if (!files.length) return;
    setBusy(true);
    try {
      for (const file of Array.from(files)) {
        const asset = await api.upload(file); setAssets(current => [asset, ...current]);
        if (asset.type === 'image' && project) {
          const scene = await api.createScene(project.id, { ...newScene(scenes.length), title: file.name, visual_description: 'Imported image', media_path: asset.url });
          setScenes(current => [...current, scene]); setSelectedId(scene.id);
        }
      }
      setNotice('Upload complete. Images are added to the active scene timeline.');
    } catch (error) { setNotice((error as Error).message); }
    finally { setBusy(false); }
  };
  const reorder = async (from: number, to: number) => {
    if (to < 0 || to >= scenes.length || from === to) return;
    const next = [...scenes]; const [item] = next.splice(from, 1); next.splice(to, 0, item);
    setScenes(next);
    await Promise.all(next.map((scene, position) => api.updateScene(scene.id, { ...scene, position }).catch(error => setNotice(error.message))));
  };
  const makeScript = async () => {
    if (!project) { setNotice('Create or select a project first.'); return; }
    if (!topic.trim()) { setNotice('Enter a video topic first.'); return; }
    setBusy(true);
    try { const result = await api.script(project.id, topic); setScript(result.content); setNotice(`Script generated using ${result.provider} mode.`); }
    catch (error) { setNotice((error as Error).message); }
    finally { setBusy(false); }
  };
  const speak = () => {
    const speech = window as SpeechWindow;
    if (!selected?.narration.trim()) { setNotice('Add narration to this scene before voice preview.'); return; }
    if (!speech.speechSynthesis || !speech.SpeechSynthesisUtterance) { setNotice('Speech synthesis is not available in this browser.'); return; }
    speech.speechSynthesis.cancel();
    const utterance = new speech.SpeechSynthesisUtterance(selected.narration);
    utterance.onend = () => setNotice('Voice preview finished. Audio is not added to the MP4 export in this MVP.');
    speech.speechSynthesis.speak(utterance);
  };
  const exportVideo = async () => {
    if (!project) { setNotice('Create or select a project first.'); return; }
    setBusy(true);
    try { const result = await api.render(project.id, aspect); setNotice('MP4 render completed. Download is ready.'); window.location.assign(result.download_url); }
    catch (error) { setNotice((error as Error).message); }
    finally { setBusy(false); }
  };
  const onDrop = (event: React.DragEvent<HTMLDivElement>) => { event.preventDefault(); const from = Number(event.dataTransfer.getData('scene-index')); const to = Number(event.currentTarget.dataset.index); if (Number.isFinite(from) && Number.isFinite(to)) void reorder(from, to); };
  const removeScene = async () => { if (!selected) return; try { await api.deleteScene(selected.id); const next = scenes.filter(scene => scene.id !== selected.id); setScenes(next); setSelectedId(next[0]?.id ?? null); } catch (error) { setNotice((error as Error).message); } };

  return <div className="app-shell">
    <aside className="sidebar"><a className="brand" href="#home"><span className="brand-icon">F</span><span>frame<span className="accent">flow</span><small>AI VIDEO STUDIO</small></span></a><p className="side-label">WORKSPACE</p><nav><a className="nav active" href="#studio">▦ &nbsp; Studio</a><a className="nav" href="#media" onClick={() => fileRef.current?.click()}>▧ &nbsp; Media library</a><a className="nav" href="#script">✦ &nbsp; Script studio</a></nav><div className="sidebar-bottom"><span className="online-dot"/> Local workspace <small>Zero-cost mode</small></div></aside>
    <main className="main"><header className="topbar"><div><span className="muted">Workspace /</span> <b>{project?.title || 'New video'}</b></div><div className="top-right"><span className="save-indicator">● All changes saved</span><button className="button primary" onClick={() => void createProject()}>＋ New project</button></div></header>
      <div className="content"><section className="welcome"><div><span className="overline">YOUR CREATIVE WORKSPACE</span><h1>Make your next story <em>move.</em></h1><p>Build scenes, bring your media, and render a video on your own machine.</p></div><div className="welcome-mark">✳</div></section>
        {notice && <div className="notice" role="status">{notice}<button onClick={() => setNotice('')} aria-label="Dismiss">×</button></div>}
        <section className="toolbar"><div className="project-select"><label htmlFor="project">PROJECT</label><select id="project" value={project?.id ?? ''} onChange={event => setProject(projects.find(item => item.id === Number(event.target.value)) ?? null)}><option value="">Select project</option>{projects.map(item => <option value={item.id} key={item.id}>{item.title}</option>)}</select></div><div className="toolbar-spacer"/><button className="button secondary" onClick={() => fileRef.current?.click()}>↑ Import media</button><button className="button primary" onClick={() => void exportVideo()} disabled={busy}>⇧ {busy ? 'Working…' : 'Export MP4'}</button></section>
        <div className="workspace-grid"><section className="panel preview-panel"><div className="panel-title"><div><span className="overline">LIVE PREVIEW</span><h2>{selected?.title || 'Your video preview'}</h2></div><span className="ratio-chip">{aspect}</span></div><div className={`preview ${aspect === '9:16' ? 'portrait' : aspect === '1:1' ? 'square' : ''}`}>{selected?.media_path ? <img src={selected.media_path} alt={selected.visual_description || selected.title}/> : <div className="preview-placeholder"><span>✦</span><b>{selected?.visual_description || 'Add an image scene to preview your film'}</b><small>Imported images appear here</small></div>}<div className="preview-overlay">{selected?.overlay && <b>{selected.overlay}</b>}<span>{selected?.narration || 'Scene narration preview'}</span></div><button className="play-button" aria-label="Preview narration" onClick={speak}>▶</button></div><div className="preview-footer"><span>00:{String(Math.floor(duration)).padStart(2, '0')} total</span><span>{scenes.length} scenes</span><button className="text-button" onClick={speak}>♫ Preview voice</button></div></section>
          <aside className="panel inspector"><div className="panel-title"><div><span className="overline">SCENE INSPECTOR</span><h2>{selected?.title || 'No scene selected'}</h2></div>{selected && <button className="icon-button" onClick={() => void removeScene()} aria-label="Delete scene">⌫</button>}</div>{selected ? <><label>Scene title<input value={selected.title} onChange={event => void patchScene({ title: event.target.value })}/></label><label>Visual description<textarea value={selected.visual_description} onChange={event => void patchScene({ visual_description: event.target.value })} placeholder="Describe the shot"/></label><label>Narration<textarea value={selected.narration} onChange={event => void patchScene({ narration: event.target.value })} placeholder="Write what the audience hears"/></label><div className="field-row"><label>Duration (sec)<input type="number" min="0.5" max="300" value={selected.duration} onChange={event => void patchScene({ duration: Math.max(0.5, Number(event.target.value)) })}/></label><label>Transition<select value={selected.transition} onChange={event => void patchScene({ transition: event.target.value })}><option>cut</option><option>fade</option><option>dissolve</option></select></label></div><label>Text overlay<input value={selected.overlay} onChange={event => void patchScene({ overlay: event.target.value })} placeholder="Optional title"/></label><button className="button secondary full" onClick={speak}>♫ Speak narration (browser)</button></> : <p className="empty-copy">Select a project and add a scene to get started.</p>}</aside></div>
        <section className="panel timeline-panel"><div className="panel-title"><div><span className="overline">STORYBOARD</span><h2>Scene timeline <small>{scenes.length} clips · {duration}s</small></h2></div><button className="button secondary" onClick={() => void addScene()}>＋ Add scene</button></div><div className="timeline" onDragOver={event => event.preventDefault()}>{scenes.map((scene, index) => <button key={scene.id} className={`clip ${selected?.id === scene.id ? 'chosen' : ''}`} draggable onDragStart={event => event.dataTransfer.setData('scene-index', String(index))} onDrop={onDrop} data-index={index} onClick={() => setSelectedId(scene.id)}><div className="clip-image">{scene.media_path ? <img src={scene.media_path} alt=""/> : <span>✧</span>}<small>{String(index + 1).padStart(2, '0')}</small><div className="move-controls"><span onClick={event => { event.stopPropagation(); void reorder(index, index - 1); }}>‹</span><span onClick={event => { event.stopPropagation(); void reorder(index, index + 1); }}>›</span></div></div><b>{scene.title}</b><small>{scene.duration}s · {scene.transition}</small></button>)}{scenes.length === 0 && <div className="empty-timeline">No scenes yet. Add a scene or import an image to start your timeline.</div>}</div></section>
        <div className="lower-grid"><section className="panel script-panel" id="script"><div className="panel-title"><div><span className="overline">SCRIPT STUDIO</span><h2>Start with a story</h2></div><button className="button secondary" onClick={() => void makeScript()} disabled={busy}>✦ Generate locally</button></div><input className="topic-input" aria-label="Video topic" value={topic} onChange={event => setTopic(event.target.value)} placeholder="Describe your video idea"/><textarea aria-label="Script draft" value={script} onChange={event => setScript(event.target.value)} placeholder="Your local mock script will show here. Edit it freely."/></section><section className="panel export-panel"><span className="overline">EXPORT SETTINGS</span><h2>Ready for your platform</h2><label>Aspect ratio<select value={aspect} onChange={event => setAspect(event.target.value)}><option value="16:9">16:9 · YouTube</option><option value="9:16">9:16 · Shorts / Reels</option><option value="1:1">1:1 · Square</option></select></label><p>Local FFmpeg rendering creates H.264 MP4 from image scenes. Video generation is not configured.</p><button className="button primary full" onClick={() => void exportVideo()} disabled={busy}>Render and download</button></section></div>
        <section className="panel media-panel" id="media"><div className="panel-title"><div><span className="overline">MEDIA LIBRARY</span><h2>Your production assets <small>{assets.length} items</small></h2></div><button className="button secondary" onClick={() => fileRef.current?.click()}>↑ Upload files</button></div><div className="drop-zone" onDragOver={event => event.preventDefault()} onDrop={event => { event.preventDefault(); void uploadFiles(event.dataTransfer.files); }} onClick={() => fileRef.current?.click()}><b>Drop images, clips, or audio here</b><span>or click to browse · Upload limit configured on server</span><input ref={fileRef} type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4,video/quicktime,audio/mpeg,audio/wav,audio/mp4" onChange={event => { if (event.target.files) void uploadFiles(event.target.files); event.target.value = ''; }}/></div>{assets.length > 0 && <div className="asset-list">{assets.map(asset => <div className="asset" key={asset.id}><span>{asset.type === 'image' ? '▧' : asset.type === 'audio' ? '♫' : '▷'}</span><b>{asset.filename}</b><small>{(asset.size_bytes / 1024 / 1024).toFixed(1)} MB</small></div>)}</div>}</section>
      </div>
    </main>
  </div>;
}
