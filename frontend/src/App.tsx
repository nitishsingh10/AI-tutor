import { lazy, Suspense, useEffect, useMemo, useRef, useState } from 'react';
import {
  Activity, ArrowLeft, ArrowRight, BookOpen, Bot, Check, ChevronDown, ChevronLeft,
  ChevronRight, CircleHelp, Code2, Compass, Gauge, GraduationCap, House, Layers3, Lightbulb,
  LoaderCircle, LockKeyhole, MessageCircle, Play, RotateCcw, Search, Target, Terminal,
  Waypoints,
} from 'lucide-react';
import {
  completeLesson, completeSession, createSession, createSimulation, getLesson, getMessages,
  getProblem, getProgress, getRecommendations, getSession, getSimulation, getTopic, getTopicVisualization,
  getLanguages, listCategories, listLessons, listProblems, listSessions, listTopics, loadIdentity,
  runCode, startLesson, stepSimulation, streamMessage, submitProblem,
} from './api-v1';
import { ApiError } from './api-v1';
import { ChallengeCompanion } from './components/ChallengeCompanion';
import SimulationStage from './components/SimulationStage';
import TutorPanel from './components/TutorPanel';
import type {
  ApiLanguage, CategorySummary, CodeRunResponse, LearningMode, LearningSession, LessonDetail, ProblemDetail,
  ProblemSummary, ProgressSummary, Recommendation, SimulationTrace, SubmissionResponse, TopicDetail,
  TopicSummary, TutorMessage, UserProfile,
} from './types-v1';

const HeroTracePreview = lazy(() => import('./components/HeroTracePreview'));
type Page = 'home' | 'challenge' | 'explore' | 'workspace' | 'progress' | 'custom';
const LANGUAGES: ApiLanguage[] = ['python', 'javascript', 'cpp', 'java'];

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Something went wrong. Please try again.';
}

function pretty(value: string) {
  return value.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function Brand() {
  return <div className="brand-lockup"><div className="brand-mark"><Waypoints size={20} strokeWidth={1.8} aria-hidden="true" /></div><div><strong>TraceLab</strong><span>DSA, made visible</span></div></div>;
}

function StatusPill({ children, tone = '' }: { children: React.ReactNode; tone?: string }) {
  return <span className={`status-pill ${tone}`}>{children}</span>;
}

function TopicTile({ topic, onOpen, compact = false }: { topic: TopicSummary; onOpen: (topic: TopicSummary) => void; compact?: boolean }) {
  const availability = topic.implementation_status === 'full' ? 'Interactive lesson' : topic.implementation_status === 'guided' ? 'Guided lesson' : 'Tutor Q&A';
  return (
    <article className={`product-topic-card ${topic.is_featured ? 'featured' : ''} ${compact ? 'compact' : ''}`}>
      <div className="product-topic-meta"><span>{topic.category_name}</span><span className="difficulty-tag">{pretty(topic.difficulty)}</span></div>
      <div className="product-topic-icon"><Layers3 size={18} aria-hidden="true" /></div>
      <h3>{topic.title}</h3>
      <p>{topic.summary}</p>
      <div className="product-topic-foot"><span><span className={`capability-dot ${topic.capabilities.simulator ? 'on' : ''}`} aria-hidden="true" />{availability}</span><span>{topic.complexity_time}</span></div>
      <button type="button" className="topic-open" onClick={() => onOpen(topic)}>{compact ? 'Open' : 'Start learning'} <ArrowRight size={14} aria-hidden="true" /></button>
    </article>
  );
}

function App() {
  const [page, setPage] = useState<Page>('home');
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [categories, setCategories] = useState<CategorySummary[]>([]);
  const [topics, setTopics] = useState<TopicSummary[]>([]);
  const [progress, setProgress] = useState<ProgressSummary | null>(null);
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [sessions, setSessions] = useState<LearningSession[]>([]);
  const [session, setSession] = useState<LearningSession | null>(null);
  const [topic, setTopic] = useState<TopicDetail | null>(null);
  const [lesson, setLesson] = useState<LessonDetail | null>(null);
  const [messages, setMessages] = useState<TutorMessage[]>([]);
  const [simulation, setSimulation] = useState<SimulationTrace | null>(null);
  const [problems, setProblems] = useState<ProblemSummary[]>([]);
  const [problem, setProblem] = useState<ProblemDetail | null>(null);
  const [languages, setLanguages] = useState<{ execution_available: boolean; execution_mode: string } | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [query, setQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [difficultyFilter, setDifficultyFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');
  const [customTopic, setCustomTopic] = useState('');
  const [customQuestion, setCustomQuestion] = useState('');
  const [chatInput, setChatInput] = useState('');
  const [tutorMode, setTutorMode] = useState<LearningMode>('teaching');
  const [streamingText, setStreamingText] = useState('');
  const [selectedLanguage, setSelectedLanguage] = useState<ApiLanguage>('python');
  const [code, setCode] = useState('');
  const [stdin, setStdin] = useState('');
  const [codeResult, setCodeResult] = useState<CodeRunResponse | null>(null);
  const [submission, setSubmission] = useState<SubmissionResponse | null>(null);
  const [sceneUnavailable, setSceneUnavailable] = useState(false);
  const [practiceOpen, setPracticeOpen] = useState(false);

  useEffect(() => {
    let cancelled = false;
    async function bootstrap() {
      setLoading(true);
      setError('');
      try {
        const user = await loadIdentity();
        if (cancelled) return;
        setProfile(user);
        setSelectedLanguage(user.preferred_language);
        const [categoryResult, topicResult, progressResult, recommendationResult, sessionResult, languageResult] = await Promise.allSettled([
          listCategories(), listTopics(), getProgress(), getRecommendations(), listSessions(), getLanguages(),
        ]);
        if (cancelled) return;
        if (categoryResult.status === 'fulfilled') setCategories(categoryResult.value);
        if (topicResult.status === 'fulfilled') setTopics(topicResult.value);
        if (progressResult.status === 'fulfilled') setProgress(progressResult.value);
        if (recommendationResult.status === 'fulfilled') setRecommendations(recommendationResult.value);
        if (sessionResult.status === 'fulfilled') setSessions(sessionResult.value);
        if (languageResult.status === 'fulfilled') setLanguages(languageResult.value);
        if (topicResult.status === 'rejected') setError(errorMessage(topicResult.reason));
      } catch (err) {
        if (!cancelled) setError(errorMessage(err));
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void bootstrap();
    return () => { cancelled = true; };
  }, []);

  const activeSavedSession = sessions.find((item) => item.status === 'active') ?? null;
  const visibleTopics = useMemo(() => topics.filter((item) => {
    const matchesQuery = !query.trim() || `${item.title} ${item.summary} ${item.category_name} ${item.tags.join(' ')}`.toLowerCase().includes(query.toLowerCase());
    const matchesCategory = categoryFilter === 'all' || item.category_id === categoryFilter;
    const matchesDifficulty = difficultyFilter === 'all' || item.difficulty === difficultyFilter;
    const matchesStatus = statusFilter === 'all' || item.implementation_status === statusFilter;
    return matchesQuery && matchesCategory && matchesDifficulty && matchesStatus;
  }), [topics, query, categoryFilter, difficultyFilter, statusFilter]);

  async function openTopic(selection: TopicSummary) {
    if (!profile || busy) return;
    setBusy(true); setError(''); setNotice(''); setPage('workspace'); setSession(null); setTopic(null); setLesson(null);
    setMessages([]); setSimulation(null); setProblem(null); setProblems([]); setCodeResult(null); setSubmission(null); setPracticeOpen(false); setSceneUnavailable(false);
    try {
      const [detail, lessonList, problemList, visualization] = await Promise.all([
        getTopic(selection.topic_id),
        listLessons(selection.topic_id).catch(() => []),
        listProblems(selection.topic_id).catch(() => []),
        getTopicVisualization(selection.topic_id).catch(() => null),
      ]);
      const firstLesson = lessonList[0] ?? null;
      const freshSession = await createSession({
        topic_id: selection.topic_id,
        current_lesson_id: firstLesson?.lesson_id ?? null,
        language: profile.preferred_language,
        learner_level: profile.learner_level,
        learning_mode: 'guided',
      });
      setSession(freshSession); setTopic(detail); setProblems(problemList);
      if (firstLesson) {
        const lessonData = await getLesson(firstLesson.lesson_id);
        setLesson(lessonData);
        await startLesson(freshSession.session_id, firstLesson.lesson_id);
      }
      if (problemList[0]) {
        const problemData = await getProblem(problemList[0].problem_id).catch(() => null);
        setProblem(problemData);
        if (problemData) setCode(problemData.starter_code[profile.preferred_language] ?? problemData.starter_code.python ?? '');
      } else if (firstLesson) {
        setCode(firstLesson ? '' : '');
      }
      if (detail.capabilities.simulator && visualization?.supported && visualization.default_input) {
        try {
          const trace = await createSimulation(selection.topic_id, freshSession.session_id, visualization.default_input);
          setSimulation(trace);
        } catch (simError) {
          setNotice(`The simulator could not start: ${errorMessage(simError)}`);
        }
      }
      setSessions((previous) => [freshSession, ...previous.filter((item) => item.session_id !== freshSession.session_id)]);
    } catch (err) {
      setError(errorMessage(err));
    } finally { setBusy(false); }
  }

  async function resumeSession(saved: LearningSession) {
    if (busy) return;
    setBusy(true); setError(''); setNotice(''); setPage('workspace'); setSession(saved); setTopic(null); setLesson(null); setMessages([]); setSimulation(null); setProblems([]); setProblem(null); setSceneUnavailable(false);
    try {
      const fresh = await getSession(saved.session_id);
      const [messageResult, topicResult] = await Promise.all([
        getMessages(saved.session_id).catch(() => ({ session_id: saved.session_id, messages: [] })),
        fresh.topic_id ? getTopic(fresh.topic_id).catch(() => null) : Promise.resolve(null),
      ]);
      setSession(fresh); setMessages(messageResult.messages); setTopic(topicResult);
      if (fresh.current_lesson_id) {
        const lessonData = await getLesson(fresh.current_lesson_id).catch(() => null);
        setLesson(lessonData);
      }
      if (fresh.topic_id) {
        const problemList = await listProblems(fresh.topic_id).catch(() => []);
        setProblems(problemList);
        if (problemList[0]) {
          const problemData = await getProblem(problemList[0].problem_id).catch(() => null);
          setProblem(problemData);
          if (problemData) setCode(problemData.starter_code[fresh.language] ?? problemData.starter_code.python ?? '');
        }
      }
      if (fresh.active_simulation_id) setSimulation(await getSimulation(fresh.active_simulation_id).catch(() => null));
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  async function startCustom(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!profile || !customQuestion.trim() || busy) return;
    setBusy(true); setError(''); setNotice(''); setPage('workspace'); setLesson(null); setTopic(null); setSimulation(null); setProblems([]); setProblem(null); setPracticeOpen(false);
    try {
      const fresh = await createSession({ topic_id: null, custom_topic: customTopic.trim() || null, custom_question: customQuestion.trim(), language: profile.preferred_language, learner_level: profile.learner_level, learning_mode: 'teaching' });
      setSession(fresh); setMessages([]); setSessions((previous) => [fresh, ...previous]);
      await sendTutorMessage(fresh, customQuestion.trim(), 'teaching');
      setCustomQuestion('');
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  async function sendTutorMessage(target: LearningSession, content: string, mode = target.learning_mode) {
    if (!content.trim()) return;
    setError(''); setStreamingText('');
    await streamMessage(target.session_id, content.trim(), mode, {
      onDelta: (delta) => setStreamingText((current) => current + delta),
      onComplete: ({ user_message, tutor_message }) => {
        setMessages((previous) => [...previous, user_message, tutor_message]);
        setStreamingText('');
        setSession((current) => current?.session_id === target.session_id ? { ...current, message_count: current.message_count + 2 } : current);
      },
      onError: (message) => setError(message),
    });
    const [fresh, progressData] = await Promise.all([
      getSession(target.session_id).catch(() => target),
      getProgress().catch(() => null),
    ]);
    setSession(fresh); setSessions((previous) => previous.map((item) => item.session_id === fresh.session_id ? fresh : item)); if (progressData) setProgress(progressData);
  }

  function changeLanguage(next: ApiLanguage) {
    if (next === selectedLanguage) return;
    const currentStarter = problem?.starter_code[selectedLanguage] ?? lesson?.code_blocks[selectedLanguage] ?? '';
    const shouldSwapStarter = code.trim() === '' || code === currentStarter;
    setSelectedLanguage(next);
    if (shouldSwapStarter) setCode(problem?.starter_code[next] ?? lesson?.code_blocks[next] ?? '');
  }

  useEffect(() => {
    if (session?.learning_mode) setTutorMode(session.learning_mode);
  }, [session?.session_id, session?.learning_mode]);

  async function submitChat(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session || !chatInput.trim() || busy) return;
    const content = chatInput;
    setBusy(true); setChatInput('');
    try { await sendTutorMessage(session, content, tutorMode); }
    catch (err) { setError(errorMessage(err)); setChatInput(content); }
    finally { setBusy(false); }
  }

  async function moveSimulation(direction: 'forward' | 'backward' | 'goto', stepIndex?: number) {
    if (!simulation || busy) return;
    setBusy(true); setError('');
    try { setSimulation(await stepSimulation(simulation.simulation_id, direction, stepIndex)); }
    catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  async function markLessonComplete() {
    if (!session || !lesson || busy) return;
    setBusy(true); setError('');
    try {
      await completeLesson(session.session_id, lesson.lesson_id);
      const [fresh, progressData] = await Promise.all([getSession(session.session_id), getProgress()]);
      setSession(fresh); setSessions((previous) => previous.map((item) => item.session_id === fresh.session_id ? fresh : item)); setProgress(progressData);
      setNotice('Lesson complete. Your progress has been saved.');
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  async function finishSession() {
    if (!session || busy) return;
    setBusy(true); setError('');
    try {
      const fresh = await completeSession(session.session_id);
      setSession(fresh); setSessions((previous) => previous.map((item) => item.session_id === fresh.session_id ? fresh : item));
      const progressData = await getProgress().catch(() => null); if (progressData) setProgress(progressData);
      setNotice('Session completed and saved to your learning history.');
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  async function executeCode() {
    if (!code.trim() || busy) return;
    setBusy(true); setError(''); setCodeResult(null);
    try { setCodeResult(await runCode(selectedLanguage, code, stdin)); }
    catch (err) {
      if (err instanceof ApiError && (err.status === 503 || err.code === 'EXECUTION_UNAVAILABLE')) {
        setNotice('Code execution is disabled by the current backend configuration. The sandbox endpoint is available when an execution mode is enabled.');
      } else setError(errorMessage(err));
    } finally { setBusy(false); }
  }

  async function evaluateProblem() {
    if (!problem || !session || busy || !code.trim()) return;
    setBusy(true); setError(''); setSubmission(null);
    try {
      const result = await submitProblem(problem.problem_id, selectedLanguage, code, session.session_id);
      setSubmission(result);
      const progressData = await getProgress().catch(() => null); if (progressData) setProgress(progressData);
    } catch (err) { setError(errorMessage(err)); }
    finally { setBusy(false); }
  }

  async function selectProblem(id: string) {
    try {
      const selected = await getProblem(id);
      setProblem(selected);
      setCode(selected.starter_code[selectedLanguage] ?? selected.starter_code.python ?? '');
      setSubmission(null);
    } catch (err) { setError(errorMessage(err)); }
  }

  function navigate(next: Page) {
    setPage(next); setError(''); setNotice('');
  }

  const recommendedTopics = useMemo(() => {
    const fromRecommendations = recommendations.map((recommendation) => topics.find((item) => item.topic_id === recommendation.topic_id)).filter((item): item is TopicSummary => Boolean(item));
    return [...fromRecommendations, ...topics.filter((item) => item.is_featured && !fromRecommendations.some((rec) => rec.topic_id === item.topic_id))].slice(0, 3);
  }, [recommendations, topics]);

  if (loading) return <div className="boot-screen"><Brand /><div className="boot-track"><span /></div><p>Preparing your learning space</p></div>;
  if (!profile) return <div className="boot-screen boot-error"><Brand /><section className="connection-card"><h1>TraceLab needs a connection</h1><p>{error || 'The learning service did not respond.'}</p><button className="button button-primary" onClick={() => window.location.reload()} type="button">Try again <RotateCcw size={14} aria-hidden="true" /></button></section></div>;

  return (
    <div className="app-shell product-shell">
      <a className="skip-link" href="#main-content">Skip to main content</a>
      <aside className="app-sidebar product-sidebar" aria-label="Primary sidebar">
        <Brand />
        <div className="sidebar-label">Learning space</div>
        <nav className="side-nav" aria-label="Main navigation">
          <button aria-label="Home" aria-current={page === 'home' ? 'page' : undefined} className={`side-nav-item ${page === 'home' ? 'active' : ''}`} onClick={() => navigate('home')} type="button"><House size={17} aria-hidden="true" /><span>Home</span></button>
          <button aria-label="Binary Search Challenge" aria-current={page === 'challenge' ? 'page' : undefined} className={`side-nav-item ${page === 'challenge' ? 'active' : ''}`} onClick={() => navigate('challenge')} type="button"><Target size={17} aria-hidden="true" /><span>Binary Search Challenge</span></button>
          <button aria-label="Explore DSA" aria-current={page === 'explore' ? 'page' : undefined} className={`side-nav-item ${page === 'explore' ? 'active' : ''}`} onClick={() => navigate('explore')} type="button"><Compass size={17} aria-hidden="true" /><span>Explore DSA</span><ChevronRight className="nav-trailing" size={15} aria-hidden="true" /></button>
          <button aria-label="Workspace" aria-current={page === 'workspace' ? 'page' : undefined} className={`side-nav-item ${page === 'workspace' ? 'active' : ''}`} onClick={() => navigate(session ? 'workspace' : 'explore')} type="button"><BookOpen size={17} aria-hidden="true" /><span>Workspace</span></button>
          <button aria-label="Your progress" aria-current={page === 'progress' ? 'page' : undefined} className={`side-nav-item ${page === 'progress' ? 'active' : ''}`} onClick={() => navigate('progress')} type="button"><Activity size={17} aria-hidden="true" /><span>Your progress</span></button>
          <button aria-label="Ask a question" aria-current={page === 'custom' ? 'page' : undefined} className={`side-nav-item ${page === 'custom' ? 'active' : ''}`} onClick={() => navigate('custom')} type="button"><MessageCircle size={17} aria-hidden="true" /><span>Ask a question</span></button>
        </nav>
        <div className="sidebar-section">
          <div className="sidebar-label">Pick up where you left off</div>
          {activeSavedSession ? <button className="sidebar-lesson" type="button" onClick={() => void resumeSession(activeSavedSession)}><span className="lesson-icon" aria-hidden="true"><Layers3 size={15} /></span><span className="sidebar-lesson-copy"><strong>{activeSavedSession.topic_title}</strong><span>{activeSavedSession.message_count} tutor messages</span></span><ChevronRight size={15} aria-hidden="true" /></button> : <div className="sidebar-empty">Your next lesson will show up here.</div>}
        </div>
        <div className="sidebar-bottom"><span className="status-dot" aria-hidden="true" /><span>Learning service connected</span><span className="sidebar-version">v1</span></div>
      </aside>

      <div className="app-main">
        <header className="topbar product-topbar">
          <nav className="topbar-context" aria-label="Breadcrumb"><span className="breadcrumb-root">TraceLab</span><ChevronRight size={14} aria-hidden="true" /><span>{page === 'home' ? 'Home' : page === 'challenge' ? 'Binary Search Challenge' : page === 'explore' ? 'Explore DSA' : page === 'workspace' ? 'Workspace' : page === 'progress' ? 'Your progress' : 'Ask a question'}</span></nav>
          <div className="topbar-actions"><span className="topbar-session"><span className="status-dot" aria-hidden="true" /> {profile.display_name}</span><span className="language-pill">{pretty(profile.preferred_language)}</span></div>
        </header>
        <main id="main-content" className="page-content product-content" tabIndex={-1}>
          {error && <div className="error-banner" role="alert"><span>{error}</span><button className="icon-button" type="button" aria-label="Dismiss message" onClick={() => setError('')}>×</button></div>}
          {notice && <div className="success-banner" role="status"><Check size={15} aria-hidden="true" /><span>{notice}</span><button className="icon-button" type="button" aria-label="Dismiss message" onClick={() => setNotice('')}>×</button></div>}

          {page === 'home' && (
            <HomePage profile={profile} topics={recommendedTopics} progress={progress} activeSession={activeSavedSession} onChallenge={() => navigate('challenge')} onOpen={openTopic} onResume={resumeSession} onExplore={() => navigate('explore')} onCustom={() => navigate('custom')} busy={busy} />
          )}
          {page === 'challenge' && (
            <ChallengeCompanion onExploreTopics={() => navigate('explore')} />
          )}
          {page === 'explore' && (
            <ExplorePage topics={visibleTopics} categories={categories} total={topics.length} query={query} setQuery={setQuery} category={categoryFilter} setCategory={setCategoryFilter} difficulty={difficultyFilter} setDifficulty={setDifficultyFilter} status={statusFilter} setStatus={setStatusFilter} onOpen={openTopic} busy={busy} />
          )}
          {page === 'custom' && (
            <section className="custom-page product-custom-page">
              <PageIntro eyebrow="Tutor room" title="Bring a question to the lab" description="Ask about an algorithm, share a problem, or describe the point where your reasoning gets stuck." />
              <form className="panel custom-form product-custom-form" onSubmit={(event) => void startCustom(event)}>
                <label className="field-label" htmlFor="custom-topic">Topic <span>Optional</span></label>
                <input id="custom-topic" value={customTopic} onChange={(event) => setCustomTopic(event.target.value)} placeholder="For example, Dijkstra’s algorithm" maxLength={160} />
                <label className="field-label" htmlFor="custom-question">What would you like to understand?</label>
                <textarea id="custom-question" value={customQuestion} onChange={(event) => setCustomQuestion(event.target.value)} placeholder="Paste a problem or explain what you have tried so far…" rows={7} maxLength={2000} required />
                <div className="form-footer"><span>{customQuestion.length} / 2,000</span><button className="button button-primary" type="submit" disabled={busy || !customQuestion.trim()}>{busy ? 'Opening tutor room…' : 'Start a conversation'} <ArrowRight size={15} aria-hidden="true" /></button></div>
              </form>
              <div className="custom-note"><Lightbulb size={16} aria-hidden="true" /><span>The tutor will use your message as context and guide the next step. Your conversation is saved to your learner session.</span></div>
            </section>
          )}
          {page === 'progress' && <ProgressPage progress={progress} sessions={sessions} topics={topics} onOpenTopic={(topicId) => { const found = topics.find((item) => item.topic_id === topicId); if (found) void openTopic(found); }} />}
          {page === 'workspace' && <WorkspacePage
            session={session} topic={topic} lesson={lesson} messages={messages} simulation={simulation} problems={problems} problem={problem}
            busy={busy} streamingText={streamingText} chatInput={chatInput} setChatInput={setChatInput}
            tutorMode={tutorMode} setTutorMode={setTutorMode} onChat={submitChat}
            onStep={moveSimulation} onLessonComplete={markLessonComplete} onFinish={finishSession} onOpenTopicList={() => navigate('explore')}
            onOpenChallenge={() => navigate('challenge')}
            sceneUnavailable={sceneUnavailable} onSceneUnavailable={() => setSceneUnavailable(true)} onToggleSceneView={() => setSceneUnavailable((prev) => !prev)}
            languages={LANGUAGES} selectedLanguage={selectedLanguage} setSelectedLanguage={changeLanguage}
            code={code} setCode={setCode} stdin={stdin} setStdin={setStdin} onRunCode={executeCode} codeResult={codeResult}
            onProblemSelect={selectProblem}
            onSubmitProblem={evaluateProblem} submission={submission} practiceOpen={practiceOpen} setPracticeOpen={setPracticeOpen}
            runtimeAvailable={languages?.execution_available ?? false}
          />}
        </main>
      </div>
    </div>
  );
}

function PageIntro({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return <div className="page-heading product-page-heading"><span className="eyebrow"><span className="eyebrow-mark" aria-hidden="true" />{eyebrow}</span><h1>{title}</h1><p>{description}</p></div>;
}

function HomePage({ profile, topics, progress, activeSession, onChallenge, onOpen, onResume, onExplore, onCustom, busy }: {
  profile: UserProfile; topics: TopicSummary[]; progress: ProgressSummary | null; activeSession: LearningSession | null;
  onChallenge: () => void; onOpen: (topic: TopicSummary) => void; onResume: (session: LearningSession) => void; onExplore: () => void; onCustom: () => void; busy: boolean;
}) {
  return (
    <div className="home-page product-home">
      <section className="product-hero">
        <div className="product-hero-copy">
          <span className="eyebrow"><span className="eyebrow-mark" aria-hidden="true" /> A workspace for algorithmic thinking</span>
          <h1>See the step.<br /><em>Understand the why.</em></h1>
          <p>Explore how algorithms make decisions, step through the state, then explain your reasoning with a tutor that guides you forward.</p>
          <div className="home-actions">
            <button className="button button-primary button-large" type="button" onClick={onChallenge}>Start Binary Search Challenge <ArrowRight size={16} aria-hidden="true" /></button>
            {activeSession ? <button className="button button-quiet button-large" type="button" disabled={busy} onClick={() => onResume(activeSession)}>Continue {activeSession.topic_title}</button> : <button className="button button-quiet button-large" type="button" onClick={onExplore}>Browse the curriculum</button>}
          </div>
          <div className="hero-facts"><span><Waypoints size={14} aria-hidden="true" /> Deterministic traces</span><span><Bot size={14} aria-hidden="true" /> Guided tutoring</span><span><Code2 size={14} aria-hidden="true" /> Practice and code</span></div>
        </div>
        <div className="hero-product-card">
          <Suspense fallback={<div className="hero-preview-loading">Preparing the 3D trace</div>}><HeroTracePreview /></Suspense>
        </div>
      </section>

      <section className="product-stats" aria-label="Learning progress summary">
        <div><span>Topics started</span><strong>{progress?.topics_started ?? '—'}</strong><small>out of {topics.length} concepts</small></div>
        <div><span>Topics mastered</span><strong>{progress?.topics_mastered ?? '—'}</strong><small>confirmed through practice</small></div>
        <div><span>Problems solved</span><strong>{progress?.total_problems_solved ?? '—'}</strong><small>from evaluated submissions</small></div>
        <div className="welcome-stat"><span>Learning as</span><strong>{profile.display_name}</strong><small>{pretty(profile.learner_level)} · {pretty(profile.preferred_language)}</small></div>
      </section>

      <section className="home-section home-library product-library">
        <div className="section-heading"><div><span className="eyebrow">A good next step</span><h2>Start with a concept</h2><p>Choose a topic and open a learning workspace built around its capabilities.</p></div><button className="text-button" type="button" onClick={onExplore}>Explore all topics <ArrowRight size={14} aria-hidden="true" /></button></div>
        {topics.length ? <div className="product-topic-grid">{topics.slice(0, 3).map((item) => <TopicTile key={item.topic_id} topic={item} onOpen={onOpen} compact />)}</div> : <div className="empty-catalog"><Search size={18} aria-hidden="true" /><span>The curriculum could not be loaded. Check that the learning service is running.</span></div>}
      </section>

      <section className="product-method">
        <div className="method-heading"><span className="eyebrow">Built around understanding</span><h2>Move from a trace to your own reasoning.</h2></div>
        <div className="product-method-steps"><article><span>01</span><div className="method-icon"><Waypoints size={17} aria-hidden="true" /></div><h3>See decisions clearly</h3><p>Follow deterministic steps returned by the simulator.</p></article><article><span>02</span><div className="method-icon"><GraduationCap size={17} aria-hidden="true" /></div><h3>Explain your thinking</h3><p>Get feedback from the tutor in the context of your lesson.</p></article><article><span>03</span><div className="method-icon"><Terminal size={17} aria-hidden="true" /></div><h3>Make it executable</h3><p>Try practice problems and check code when execution is enabled.</p></article></div>
      </section>
      <footer className="home-footer product-footer"><Brand /><span>Teach, don’t tell. Make every step count.</span><button type="button" onClick={onCustom}><CircleHelp size={14} aria-hidden="true" /> Ask a question</button></footer>
    </div>
  );
}

function ExplorePage({ topics, categories, total, query, setQuery, category, setCategory, difficulty, setDifficulty, status, setStatus, onOpen, busy }: {
  topics: TopicSummary[]; categories: CategorySummary[]; total: number; query: string; setQuery: (value: string) => void;
  category: string; setCategory: (value: string) => void; difficulty: string; setDifficulty: (value: string) => void;
  status: string; setStatus: (value: string) => void; onOpen: (topic: TopicSummary) => void; busy: boolean;
}) {
  return (
    <section className="explore-page product-explore">
      <PageIntro eyebrow={`Curriculum · ${categories.length} categories`} title="Explore DSA" description="Find a topic, check the learning tools it supports, and start at the right depth." />
      <div className="explore-toolbar">
        <label className="catalog-search"><Search size={16} aria-hidden="true" /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search algorithms and concepts" aria-label="Search the curriculum" /></label>
        <select aria-label="Filter by category" value={category} onChange={(event) => setCategory(event.target.value)}><option value="all">All categories</option>{categories.map((item) => <option key={item.category_id} value={item.category_id}>{item.name} · {item.topic_count}</option>)}</select>
        <select aria-label="Filter by difficulty" value={difficulty} onChange={(event) => setDifficulty(event.target.value)}><option value="all">Any level</option><option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select>
        <select aria-label="Filter by learning support" value={status} onChange={(event) => setStatus(event.target.value)}><option value="all">All availability</option><option value="full">Interactive</option><option value="guided">Guided</option><option value="catalog_only">Tutor Q&amp;A</option></select>
      </div>
      <div className="catalog-results-line"><span>{topics.length} of {total} topics</span><span>Availability varies by topic and is shown on each card.</span></div>
      {topics.length ? <div className="product-topic-grid explore-grid">{topics.map((item) => <TopicTile key={item.topic_id} topic={item} onOpen={onOpen} />)}</div> : <div className="empty-catalog"><Search size={18} aria-hidden="true" /><span>No topics match those filters.</span></div>}
      {busy && <div className="busy-overlay" role="status" aria-live="polite"><LoaderCircle className="spin" size={18} aria-hidden="true" /> Opening your lesson</div>}
    </section>
  );
}

function WorkspacePage(props: {
  session: LearningSession | null; topic: TopicDetail | null; lesson: LessonDetail | null; messages: TutorMessage[]; simulation: SimulationTrace | null;
  problems: ProblemSummary[]; problem: ProblemDetail | null; busy: boolean; streamingText: string; chatInput: string;
  setChatInput: (value: string) => void; tutorMode: LearningMode; setTutorMode: (mode: LearningMode) => void; onChat: (event: React.FormEvent<HTMLFormElement>) => void;
  onStep: (direction: 'forward' | 'backward' | 'goto', index?: number) => void; onLessonComplete: () => void; onFinish: () => void;
  onOpenTopicList: () => void; onOpenChallenge: () => void; sceneUnavailable: boolean; onSceneUnavailable: () => void; onToggleSceneView: () => void;
  languages: ApiLanguage[];
  selectedLanguage: ApiLanguage; setSelectedLanguage: (value: ApiLanguage) => void; code: string; setCode: (value: string) => void;
  stdin: string; setStdin: (value: string) => void; onRunCode: () => void; codeResult: CodeRunResponse | null;
  onProblemSelect: (id: string) => void; onSubmitProblem: () => void; submission: SubmissionResponse | null;
  practiceOpen: boolean; setPracticeOpen: (value: boolean) => void; runtimeAvailable: boolean;
}) {
  const { session, topic, lesson, messages, simulation, problem, problems, busy, streamingText } = props;
  const [activeLessonStep, setActiveLessonStep] = useState(0);
  const [codeOpen, setCodeOpen] = useState(false);
  const codeSectionRef = useRef<HTMLElement | null>(null);
  useEffect(() => setActiveLessonStep(0), [lesson?.lesson_id]);
  const lessonStep = lesson?.sections[Math.min(activeLessonStep, Math.max(0, (lesson?.sections.length ?? 1) - 1))];
  function openCodeSection() {
    setCodeOpen(true);
    window.requestAnimationFrame(() => codeSectionRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }));
  }
  if (!session) return <section className="workspace-empty"><div className="workspace-empty-icon"><BookOpen size={24} aria-hidden="true" /></div><span className="eyebrow">Learning workspace</span><h1>Choose where to begin.</h1><p>Open a topic from the curriculum to start a session with the lesson tools it supports.</p><button className="button button-primary" type="button" onClick={props.onOpenTopicList}>Explore topics <ArrowRight size={14} aria-hidden="true" /></button></section>;
  const currentFrame = simulation?.steps.find((item) => item.step_index === simulation.current_step);
  const isLessonComplete = Boolean(lesson && session.lessons_completed.includes(lesson.lesson_id));
  const progressPercent = isLessonComplete ? 100 : 0;
  const supports2DToggle = simulation && (simulation.viz_type === 'binary_search' || simulation.viz_type === 'array_pointers' || simulation.viz_type === 'sorting');
  return (
    <section className="workspace-page product-workspace">
      <div className="workspace-title-row product-workspace-title">
        <div><button type="button" className="back-link" onClick={props.onOpenTopicList}><ArrowLeft size={14} aria-hidden="true" /> All topics</button><span className="eyebrow"><span className="status-dot" aria-hidden="true" /> {session.status === 'completed' ? 'Session complete' : 'Learning session'}</span><h1>{lesson?.title ?? topic?.title ?? session.custom_topic ?? session.topic_title}</h1><p>{lesson?.summary ?? topic?.summary ?? session.custom_question ?? 'Ask the tutor to work through the concept with you.'}</p></div>
        <div className="workspace-session-meta"><StatusPill tone={session.status === 'completed' ? 'done' : ''}>{pretty(session.learning_mode)}</StatusPill><span>{pretty(session.language)}</span><button className="button button-outline button-small" type="button" onClick={props.onFinish} disabled={busy || session.status === 'completed'}>Finish session</button></div>
      </div>
      {topic?.topic_id === 'binary_search' && (
        <div className="success-banner challenge-callout-banner">
          <Target size={15} aria-hidden="true" />
          <span>Practising the official 3-turn Binary Search Concept Card exercise?</span>
          <button type="button" className="button button-primary button-small" onClick={props.onOpenChallenge}>Open 3-Turn Challenge Mode <ArrowRight size={13} aria-hidden="true" /></button>
        </div>
      )}
      {lesson && <div className="lesson-progress-strip"><div><span>LESSON</span><strong>{lesson.title}</strong></div><div className="lesson-progress-track"><span style={{ width: `${isLessonComplete ? 100 : progressPercent}%` }} /></div><span>{isLessonComplete ? 'Complete' : `${lesson.estimated_minutes} min`}</span></div>}
      <div className="workspace-grid product-workspace-grid">
        <div className="workspace-primary product-workspace-primary">
          {simulation && <section className="simulation-panel panel">
            <div className="panel-header simulation-panel-header"><div className="simulation-heading"><div className="panel-icon"><Waypoints size={17} aria-hidden="true" /></div><div><h2>Algorithm trace</h2><span>Backend-generated · deterministic</span></div></div><div className="tutor-heading-actions">{supports2DToggle && <button type="button" className="viz-flat-button" aria-pressed={props.sceneUnavailable} onClick={props.onToggleSceneView}>{props.sceneUnavailable ? '3D view' : 'Accessible 2D view'}</button>}<StatusPill>{simulation.current_step} / {simulation.total_steps} steps</StatusPill></div></div>
            <div className="simulation-stage">
              <SimulationStage simulation={simulation} sceneUnavailable={props.sceneUnavailable} onSceneUnavailable={props.onSceneUnavailable} />
              <div className="simulation-caption"><span>{currentFrame?.operation_performed ? pretty(currentFrame.operation_performed) : simulation.completion_status === 'ready' ? 'Ready to begin' : 'Current step'}</span><p>{currentFrame?.explanation ?? (simulation.explanation || 'Advance the trace to inspect the algorithm state.')}</p></div>
            </div>
            <div className="simulation-controls"><button className="icon-button" type="button" aria-label="Previous trace step" disabled={busy || simulation.current_step <= 0} onClick={() => props.onStep('backward')}><ChevronLeft size={17} aria-hidden="true" /></button><button className="button button-primary button-small" type="button" disabled={busy || simulation.current_step >= simulation.total_steps} onClick={() => props.onStep('forward')}><Play size={13} aria-hidden="true" /> Step forward</button><input type="range" min="0" max={simulation.total_steps} value={simulation.current_step} onChange={(event) => props.onStep('goto', Number(event.target.value))} aria-label="Trace step" /><span className="trace-position">{simulation.current_step}/{simulation.total_steps}</span><span className="complexity-pill"><Gauge size={13} aria-hidden="true" /> {simulation.complexity_metadata.time_worst}</span></div>
          </section>}

          {lesson ? <section className="lesson-content panel" id="idea-section">
            <div className="panel-header"><div><span className="panel-kicker">THE IDEA</span><h2>Build the mental model</h2></div><span className="lesson-time">{lesson.estimated_minutes} min</span></div>
            {lesson.learning_objectives.length > 0 && <details className="objective-band"><summary>Learning goals</summary><div>{lesson.learning_objectives.map((objective) => <p key={objective}><Check size={14} aria-hidden="true" />{objective}</p>)}</div></details>}
            {lessonStep && <article className="lesson-step-card" aria-live="polite">
              <div className="lesson-step-meta"><span>Step {activeLessonStep + 1} of {lesson.sections.length}</span><span>{pretty(lessonStep.kind)}</span></div>
              <h3>{lessonStep.title}</h3>
              <p>{lessonStep.content}</p>
              {lessonStep.key_takeaways.length > 0 && <ul>{lessonStep.key_takeaways.map((item) => <li key={item}>{item}</li>)}</ul>}
              <div className="lesson-step-controls">
                <button className="button button-quiet button-small" type="button" disabled={activeLessonStep === 0} onClick={() => setActiveLessonStep((step) => Math.max(0, step - 1))}><ChevronLeft size={14} aria-hidden="true" /> Back</button>
                <span>{String(activeLessonStep + 1).padStart(2, '0')} / {String(lesson.sections.length).padStart(2, '0')}</span>
                <button className="button button-quiet button-small" type="button" disabled={activeLessonStep >= lesson.sections.length - 1} onClick={() => setActiveLessonStep((step) => Math.min(lesson.sections.length - 1, step + 1))}>Next <ChevronRight size={14} aria-hidden="true" /></button>
              </div>
            </article>}
            {lesson.examples.length > 0 && <details className="lesson-examples"><summary>Walkthrough examples <span>{lesson.examples.length}</span></summary>{lesson.examples.map((example) => <div className="lesson-example" key={example.title}><div><span className="panel-kicker">WALKTHROUGH</span><h3>{example.title}</h3></div><ol>{example.walkthrough_steps.map((step, index) => <li key={index}><span>{String(index + 1).padStart(2, '0')}</span>{step}</li>)}</ol><div className="example-output"><span>Output</span><strong>{example.output}</strong><small>{example.complexity_note}</small></div></div>)}</details>}
            <div className="lesson-complete-row"><div><Check size={15} aria-hidden="true" /><span>{isLessonComplete ? 'Progress saved for this lesson' : 'Mark the lesson complete when the core idea feels clear.'}</span></div><button className="button button-primary button-small" type="button" disabled={busy || isLessonComplete} onClick={props.onLessonComplete}>{isLessonComplete ? 'Completed' : 'Complete lesson'} <ArrowRight size={14} aria-hidden="true" /></button></div>
          </section> : !topic?.capabilities.lesson && <section className="catalog-only-note panel"><div className="panel-icon"><Lightbulb size={16} aria-hidden="true" /></div><div><h2>Start with a question</h2><p>This topic is available for tutor Q&amp;A. Ask for an explanation, example, or comparison to another concept.</p></div></section>}

          <TutorPanel
            session={session}
            topic={topic}
            messages={messages}
            streamingText={streamingText}
            chatInput={props.chatInput}
            setChatInput={props.setChatInput}
            selectedMode={props.tutorMode}
            setSelectedMode={props.setTutorMode}
            busy={busy}
            onSubmit={props.onChat}
          />

          {topic?.capabilities.practice_problems && <section className="practice-panel panel">
            <button className="practice-toggle" type="button" onClick={() => props.setPracticeOpen(!props.practiceOpen)} aria-expanded={props.practiceOpen} aria-controls="practice-panel-body"><div><div className="panel-icon"><Code2 size={17} aria-hidden="true" /></div><div><span className="panel-kicker">APPLY THE IDEA</span><h2>Practice problem</h2><p>{problem?.title ?? `${problems.length} problem${problems.length === 1 ? '' : 's'} available for this topic`}</p></div></div>{props.practiceOpen ? <ChevronDown className="chevron-up" size={18} aria-hidden="true" /> : <ChevronRight size={18} aria-hidden="true" />}</button>
              {props.practiceOpen && <div id="practice-panel-body" className="practice-content"><div className="practice-problem-copy">{problems.length > 1 && <label className="practice-select">Choose a problem<select value={problem?.problem_id ?? ''} onChange={(event) => void props.onProblemSelect(event.target.value)}>{problems.map((item) => <option key={item.problem_id} value={item.problem_id}>{item.title} · {pretty(item.difficulty)}</option>)}</select></label>}{problem ? <><div className="problem-description"><h3>{problem.title}</h3><p>{problem.description}</p>{problem.constraints.length > 0 && <div><span>Constraints</span><ul>{problem.constraints.map((item) => <li key={item}>{item}</li>)}</ul></div>}{problem.examples.slice(0, 1).map((example, index) => <pre key={index} tabIndex={0} aria-label={`Example ${index + 1}`}><code>Input: {JSON.stringify(example.input)}{'\n'}Output: {JSON.stringify(example.output)}{'\n'}{example.explanation}</code></pre>)}</div></> : <p>Practice problems are not available for this topic.</p>}</div>
              {problem && <div className="practice-editor"><CodeEditor idPrefix="practice" language={props.selectedLanguage} languages={props.languages} setLanguage={props.setSelectedLanguage} code={props.code} setCode={props.setCode} onRun={props.onSubmitProblem} busy={busy} buttonLabel="Submit solution" />{props.submission && <SubmissionResult result={props.submission} />}</div>}</div>}
          </section>}

          <section className="sandbox-panel panel" id="code-section" ref={codeSectionRef}>
            <button className="practice-toggle code-section-toggle" type="button" onClick={() => setCodeOpen(!codeOpen)} aria-expanded={codeOpen} aria-controls="sandbox-panel-body">
              <div><div className="panel-icon"><Terminal size={17} aria-hidden="true" /></div><div><span className="panel-kicker">CODE SANDBOX</span><h2>Try a small experiment</h2><p>{codeOpen ? 'Editor and execution controls' : 'Open the editor to try this idea in code'}</p></div></div>
              {codeOpen ? <ChevronDown className="chevron-up" size={18} aria-hidden="true" /> : <ChevronRight size={18} aria-hidden="true" />}
            </button>
            {codeOpen && <div id="sandbox-panel-body"><div className="sandbox-panel-meta"><span>Run a snippet with the backend’s configured execution mode.</span><StatusPill tone={props.runtimeAvailable ? 'live' : 'muted'}>{props.runtimeAvailable ? 'Runtime available' : 'Execution disabled'}</StatusPill></div><div className="sandbox-editor-wrap"><CodeEditor idPrefix="sandbox" language={props.selectedLanguage} languages={props.languages} setLanguage={props.setSelectedLanguage} code={props.code} setCode={props.setCode} onRun={props.onRunCode} busy={busy} buttonLabel="Run code" />{props.codeResult && <CodeResult result={props.codeResult} />}</div></div>}
          </section>
        </div>

        <aside className="workspace-aside product-workspace-aside" aria-label="Session details and tools">
          <section className="panel code-launch-card"><div className="panel-kicker"><Code2 size={14} aria-hidden="true" /> APPLY THE IDEA</div><h2>Try it in code</h2><p>Open a focused editor to run a snippet or submit a solution.</p><button className="button button-primary" type="button" onClick={openCodeSection}>Open code section <ArrowRight size={15} aria-hidden="true" /></button></section>
          <section className="panel workspace-side-card"><div className="panel-kicker"><BookOpen size={14} aria-hidden="true" /> IN THIS SESSION</div><h2>{topic?.title ?? session.custom_topic ?? session.topic_title}</h2><p>{topic?.summary ?? session.custom_question ?? 'A custom tutor conversation.'}</p>{topic && <><div className="side-complexity"><span>Time</span><strong>{topic.complexity_time}</strong><span>Space</span><strong>{topic.complexity_space}</strong></div><div className="capability-list"><span>Available tools</span>{[['Lesson', topic.capabilities.lesson], ['Simulator', topic.capabilities.simulator], ['Practice', topic.capabilities.practice_problems], ['Assessment', topic.capabilities.assessment]].map(([label, enabled]) => <div key={String(label)}><span className={`capability-dot ${enabled ? 'on' : ''}`} aria-hidden="true" />{label}<strong>{enabled ? 'Ready' : '—'}</strong></div>)}</div></>}</section>
          {lesson && <section className="panel lesson-outline"><h2 className="panel-kicker">LESSON STEPS</h2>{lesson.sections.map((section, index) => <button type="button" key={section.section_id} className={index === activeLessonStep ? 'outline-current' : ''} aria-current={index === activeLessonStep ? 'step' : undefined} onClick={() => setActiveLessonStep(index)}><span>{String(index + 1).padStart(2, '0')}</span><span>{section.title}</span>{index === activeLessonStep && <span className="outline-dot" aria-hidden="true" />}</button>)}</section>}
          {simulation && <section className="panel session-policy"><h2 className="panel-kicker"><Activity size={14} aria-hidden="true" /> TRACE DETAILS</h2><div className="policy-row"><span>Step</span><strong>{simulation.current_step} / {simulation.total_steps}</strong></div><div className="policy-row"><span>Worst case</span><strong>{simulation.complexity_metadata.time_worst}</strong></div><div className="policy-row"><span>Space</span><strong>{simulation.complexity_metadata.space}</strong></div><p className="policy-note">{simulation.complexity_metadata.notes}</p></section>}
          {session.misconceptions_observed.length > 0 && <section className="panel misconception-card"><h2 className="panel-kicker"><Lightbulb size={14} aria-hidden="true" /> AREAS TO REVISIT</h2>{session.misconceptions_observed.map((item) => <StatusPill key={item}>{pretty(item)}</StatusPill>)}</section>}
        </aside>
      </div>
    </section>
  );
}

function CodeEditor({ idPrefix, language, languages, setLanguage, code, setCode, onRun, busy, buttonLabel }: {
  idPrefix: string; language: ApiLanguage; languages: ApiLanguage[]; setLanguage: (value: ApiLanguage) => void; code: string; setCode: (value: string) => void;
  onRun: () => void; busy: boolean; buttonLabel: string;
}) {
  return <div className="code-editor"><div className="code-editor-top"><span className="code-window-dots" aria-hidden="true"><i /><i /><i /></span><label className="sr-only" htmlFor={`${idPrefix}-code-lang`}>Programming language</label><select id={`${idPrefix}-code-lang`} value={language} onChange={(event) => setLanguage(event.target.value as ApiLanguage)}>{languages.map((item) => <option value={item} key={item}>{pretty(item)}</option>)}</select><span className="editor-file">main.{language === 'python' ? 'py' : language === 'javascript' ? 'js' : language === 'cpp' ? 'cpp' : 'java'}</span></div><label className="sr-only" htmlFor={`${idPrefix}-code-editor`}>Code editor</label><textarea id={`${idPrefix}-code-editor`} spellCheck={false} value={code} onChange={(event) => setCode(event.target.value)} placeholder={language === 'python' ? 'print("TraceLab")' : 'Write your code here…'} /><div className="code-editor-footer"><span><LockKeyhole size={12} aria-hidden="true" /> Isolated by backend policy</span><button className="button button-primary button-small" type="button" onClick={onRun} disabled={busy || !code.trim()}><Play size={12} aria-hidden="true" /> {busy ? 'Running…' : buttonLabel}</button></div></div>;
}

function CodeResult({ result }: { result: CodeRunResponse }) {
  const unavailable = result.status === 'execution_unavailable' || result.status === 'blocked';
  return <div className={`execution-result ${result.accepted ? 'accepted' : unavailable ? 'unavailable' : 'failed'}`}><div className="execution-result-top"><span>{unavailable ? 'Runtime unavailable' : result.accepted ? 'Execution complete' : pretty(result.status)}</span><span>{result.execution_time_ms} ms · {result.isolation_level}</span></div>{result.stdout && <pre tabIndex={0} aria-label="Standard output">{result.stdout}</pre>}{result.stderr && <pre className="stderr" tabIndex={0} aria-label="Standard error">{result.stderr}</pre>}{unavailable && <p>{result.blocked_reason ?? 'Code execution is unavailable in this backend configuration.'}</p>}</div>;
}

function SubmissionResult({ result }: { result: SubmissionResponse }) {
  const passed = result.status === 'accepted';
  return <div className={`submission-result ${passed ? 'accepted' : 'failed'}`}><div><strong>{passed ? 'All tests passed' : pretty(result.status)}</strong><span>{result.passed_count} / {result.total_count} checks · {result.execution_time_ms} ms</span></div>{result.error_message && <p>{result.error_message}</p>}{result.public_results.filter((item) => !item.is_hidden).slice(0, 3).map((item) => <div className="test-case-row" key={item.case_index}><span>Case {item.case_index + 1}</span><strong>{item.passed ? 'Passed' : 'Needs work'}</strong>{item.error && <small>{item.error}</small>}</div>)}</div>;
}

function ProgressPage({ progress, sessions, topics, onOpenTopic }: { progress: ProgressSummary | null; sessions: LearningSession[]; topics: TopicSummary[]; onOpenTopic: (id: string) => void }) {
  const mastered = progress?.topics.filter((item) => item.status === 'mastered') ?? [];
  const inProgress = progress?.topics.filter((item) => item.status !== 'not_started') ?? [];
  return <section className="progress-page product-progress"><PageIntro eyebrow="Your learning record" title="Progress that means something" description="See what you have started, what you have practiced, and which concepts are ready for another pass." />
    <div className="progress-overview"><article><span>Topics started</span><strong>{progress?.topics_started ?? 0}</strong><small>concepts you have worked through</small></article><article><span>Mastered</span><strong>{progress?.topics_mastered ?? 0}</strong><small>confirmed by learning activity</small></article><article><span>Problems solved</span><strong>{progress?.total_problems_solved ?? 0}</strong><small>accepted evaluations</small></article><article><span>Learning sessions</span><strong>{progress?.total_sessions ?? sessions.length}</strong><small>saved by TraceLab</small></article></div>
    <div className="progress-columns"><section className="panel progress-list-panel"><div className="panel-header"><div><span className="panel-kicker">TOPIC MASTERY</span><h2>Your active concepts</h2></div><span>{inProgress.length} topics</span></div>{inProgress.length ? inProgress.map((item) => { const catalog = topics.find((topic) => topic.topic_id === item.topic_id); const ratio = catalog?.lesson_count ? Math.min(1, item.lessons_completed_count / catalog.lesson_count) : item.problems_attempted ? item.problems_solved / item.problems_attempted : 0; return <button className="progress-topic-row" type="button" key={item.topic_id} onClick={() => onOpenTopic(item.topic_id)}><div className="progress-topic-title"><span className="progress-topic-mark" aria-hidden="true"><Waypoints size={15} /></span><span><strong>{item.topic_title}</strong><small>{catalog?.category_name ?? item.category_id} · {pretty(item.status)}</small></span><ArrowRight size={14} aria-hidden="true" /></div><div className="progress-meter" aria-label={catalog?.lesson_count ? 'Completed lesson ratio' : 'Solved problem ratio'}><span style={{ width: `${item.status === 'mastered' ? 100 : Math.round(ratio * 100)}%` }} /></div><div className="progress-topic-foot"><span>{catalog?.lesson_count ? `${item.lessons_completed_count} / ${catalog.lesson_count} lessons` : `${item.lessons_completed_count} lessons completed`}</span><span>{item.problems_solved} / {item.problems_attempted} problems solved</span></div></button>; }) : <div className="progress-empty"><Activity size={18} aria-hidden="true" /><p>Your activity will appear here when you begin a topic.</p></div>}</section>
      <section className="panel history-panel"><div className="panel-header"><div><span className="panel-kicker">RECENT WORK</span><h2>Learning sessions</h2></div><span>{sessions.length} saved</span></div>{sessions.length ? sessions.slice(0, 6).map((item) => <div className="history-row" key={item.session_id}><span className={`history-marker ${item.status}`} aria-hidden="true" /><div><strong>{item.topic_title}</strong><small>{new Date(item.updated_at).toLocaleDateString()} · {item.message_count} messages</small></div><StatusPill tone={item.status === 'completed' ? 'done' : ''}>{item.status === 'completed' ? 'Complete' : 'In progress'}</StatusPill></div>) : <div className="progress-empty"><BookOpen size={18} aria-hidden="true" /><p>Your saved sessions will appear here.</p></div>}{mastered.length > 0 && <div className="mastered-note"><Check size={14} aria-hidden="true" /> {mastered.length} topic{mastered.length === 1 ? '' : 's'} mastered</div>}</section></div>
  </section>;
}

export default App;
