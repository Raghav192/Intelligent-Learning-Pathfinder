import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronDown, Sun, Moon, Check, Search, ArrowRight, ArrowLeft, Star, Loader2, BookOpen, Brain, Target, Shield, Layout, Database, Network, Smartphone, Users, ThumbsUp, ThumbsDown, BarChart, Activity } from 'lucide-react';
import UserProfiles from './UserProfiles';
import { Link } from "react-router-dom";
import { AuroraBackground } from './components/ui/AuroraBackground';



/* --- Context & Providers (Simulating HeroUIProvider) --- */
const ThemeContext = React.createContext();

const HeroUIProvider = ({ children }) => {
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'light');

  useEffect(() => {
    const root = window.document.documentElement;
    root.classList.remove('light', 'dark');
    root.classList.add(theme);
    localStorage.setItem('theme', theme);
  }, [theme]);

  const toggleTheme = () => setTheme(prev => prev === 'light' ? 'dark' : 'light');

  return (
    <ThemeContext.Provider value={{ theme, toggleTheme }}>
      <div className={`min-h-screen bg-transparent transition-colors duration-300 ${theme}`}>
        {children}
      </div>
    </ThemeContext.Provider>
  );
};

/* --- Custom Components --- */
const Select = ({ value, onChange, options, placeholder, loading }) => {
  const [isOpen, setIsOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (ref.current && !ref.current.contains(event.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const selectedLabel = options.find(o => o.value === value)?.label || value;

  return (
    <div className="relative w-full" ref={ref}>
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        disabled={loading}
        className={`w-full flex items-center justify-between p-3 sm:p-4 text-base sm:text-lg border-b border-border bg-transparent hover:border-primary transition-all duration-300 focus:outline-none ${!value ? 'text-muted-foreground' : 'text-foreground'}`}
      >
        <span className="truncate mr-2">{loading ? "Loading..." : (selectedLabel || placeholder)}</span>
        <ChevronDown className={`w-4 h-4 shrink-0 transition-transform duration-300 ${isOpen ? 'rotate-180' : ''}`} />
      </button>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="absolute z-50 w-full mt-2 bg-background border border-border rounded-xl shadow-2xl max-h-64 overflow-y-auto overflow-x-hidden backdrop-blur-xl"
            style={{ boxShadow: '0 10px 40px -10px rgba(0,0,0,0.1)' }}
          >
            {options.map((opt) => (
              <button
                key={opt.value}
                type="button"
                onClick={() => { onChange(opt.value); setIsOpen(false); }}
                className="w-full text-left px-4 py-3 hover:bg-muted/10 transition-colors flex items-center justify-between group"
              >
                <span className={`font-medium ${value === opt.value ? 'text-primary' : 'text-muted-foreground group-hover:text-foreground'}`}>
                  {opt.label}
                </span>
                {value === opt.value && <Check className="w-4 h-4 text-primary" />}
              </button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

/* --- Config & Helpers --- */
const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const STATIC_OPTIONS = {
  ages: ["18-24", "25-34", "35-44", "45-54", "55+"],
  experience: ["Beginner", "Intermediate", "Advanced"],
  goals: ["Career Change", "Skill Acquisition", "Upskill in Current Role", "Hobby", "Academic Credit"]
};

// Map topics to icons for visual flair
const TOPIC_ICONS = {
  'machine_learning': Brain,
  'data_science': Database,
  'web_development': Layout,
  'cybersecurity': Shield,
  'api_development': Network,
  'mobile_development': Smartphone,
  'default': BookOpen
};

const formatLabel = (str) => {
  if (!str) return '';
  return str
    .replace(/([A-Z])/g, ' $1')
    .replace(/_/g, ' ')
    .trim()
    .split(/\s+/)
    .map(w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())
    .join(' ');
};


/* --- Dashboard Component --- */
const Dashboard = ({ onBack }) => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const res = await axios.get(`${API_URL}/analytics`);
        setStats(res.data);
      } catch (err) {
        console.error("Failed to load analytics", err);
      } finally {
        setLoading(false);
      }
    };
    fetchStats();
  }, []);

  if (loading) return <div className="flex justify-center p-12"><Loader2 className="animate-spin" /></div>;
  if (!stats) return <div className="text-center p-12">Failed to load data.</div>;

  return (
    <div className="w-full max-w-6xl mx-auto space-y-12">
      <div className="flex flex-col md:flex-row items-start md:items-end justify-between mb-8 sm:mb-12 pb-6 sm:pb-8 border-b border-border/60 gap-6">
        <div>
          <div className="text-xs font-bold tracking-[0.2em] uppercase text-primary mb-2 sm:mb-4 opacity-60">Analytics</div>
          <h2 className="font-serif text-3xl sm:text-5xl md:text-6xl mb-3 tracking-tight">Educator Dashboard</h2>
          <p className="text-base sm:text-lg text-muted-foreground/80 font-light">Real-time insights on learner behavior.</p>
        </div>
        <button
          onClick={onBack}
          className="mt-6 md:mt-0 px-8 py-3 rounded-full border border-border hover:bg-foreground hover:text-background transition-all text-sm font-medium flex items-center gap-2 group"
        >
          <ArrowRight className="w-4 h-4 rotate-180 group-hover:-translate-x-1 transition-transform" />
          Back to Pathfinder
        </button>
      </div>

      {/* Top Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="p-6 bg-muted/5 rounded-2xl border border-border">
          <div className="flex items-center gap-4 mb-4">
            <Users className="text-primary" />
            <h3 className="text-lg font-medium">Total Learners</h3>
          </div>
          <p className="text-4xl font-bold">{stats.total_users}</p>
        </div>
        <div className="p-6 bg-muted/5 rounded-2xl border border-border">
          <div className="flex items-center gap-4 mb-4">
            <Activity className="text-primary" />
            <h3 className="text-lg font-medium">Total Interactions</h3>
          </div>
          <p className="text-4xl font-bold">{stats.total_interactions}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Popular Topics */}
        <div className="p-6 bg-muted/5 rounded-2xl border border-border">
          <h3 className="text-xl font-serif mb-6 flex items-center gap-2"><Target className="w-5 h-5 text-blue-500" /> Popular Topics</h3>
          <div className="space-y-4">
            {Object.entries(stats.popular_topics).map(([topic, count], i) => (
              <div key={topic} className="flex items-center justify-between">
                <span className="capitalize text-sm sm:text-base">{formatLabel(topic)}</span>
                <div className="flex items-center gap-2 w-1/2 sm:w-1/2">
                  <div className="h-1.5 sm:h-2 bg-primary/20 rounded-full flex-1 overflow-hidden">
                    <div className="h-full bg-primary transition-all duration-1000" style={{ width: `${(count / Math.max(...Object.values(stats.popular_topics))) * 100}%` }}></div>
                  </div>
                  <span className="text-xs text-muted-foreground w-8">{count}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Top Resources */}
        <div className="p-6 bg-muted/5 rounded-2xl border border-border">
          <h3 className="text-xl font-serif mb-6 flex items-center gap-2"><Star className="w-5 h-5 text-yellow-500" /> Best Rated Resources</h3>
          <div className="space-y-4">
            {stats.top_resources ? stats.top_resources.map((res, i) => (
              <div key={i} className="flex flex-col gap-1">
                <div className="text-sm font-medium truncate">{res.title}</div>
                <div className="flex items-center justify-between text-[11px] text-muted-foreground uppercase tracking-wider">
                  <span className="flex items-center gap-1">
                    <Star className="w-3 h-3 fill-yellow-400 text-yellow-400" /> {res.rating.toFixed(1)}
                  </span>
                  <span>{res.count} reviews</span>
                </div>
                <div className="h-1 bg-white/5 rounded-full mt-1 overflow-hidden">
                  <div className="h-full bg-yellow-400/40" style={{ width: `${(res.rating / 5) * 100}%` }}></div>
                </div>
              </div>
            )) : <div className="text-sm text-muted-foreground">Gathering data...</div>}
          </div>
        </div>

        {/* Experience Distribution */}
        <div className="p-6 bg-muted/5 rounded-2xl border border-border">
          <h3 className="text-xl font-serif mb-6 flex items-center gap-2"><Brain className="w-5 h-5 text-purple-500" /> Learner Levels</h3>
          <div className="space-y-4">
            {Object.entries(stats.experience_distribution).map(([level, count], i) => (
              <div key={level} className="flex items-center justify-between">
                <span className="capitalize text-sm sm:text-base">{level}</span>
                <div className="flex items-center gap-2 w-1/2">
                  <div className="h-1.5 sm:h-2 bg-purple-500/20 rounded-full flex-1 overflow-hidden">
                    <div className="h-full bg-purple-500 transition-all duration-1000" style={{ width: `${(count / Math.max(...Object.values(stats.experience_distribution))) * 100}%` }}></div>
                  </div>
                  <span className="text-xs text-muted-foreground w-8">{count}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

/* --- Main Application --- */
const PathFinder = () => {
  const { theme, toggleTheme } = React.useContext(ThemeContext);
  const [view, setView] = useState('profile'); // 'profile', 'results', 'users', 'dashboard'
  const [loading, setLoading] = useState(false);
  const [topics, setTopics] = useState([]);
  const [topicLoading, setTopicLoading] = useState(true);
  const [currentUserId, setCurrentUserId] = useState(null);

  const [formData, setFormData] = useState({
    name: '',
    age: '',
    experience: '',
    goal: '',
    topic: ''
  });

  const [results, setResults] = useState([]);
  const [scrollTrigger, setScrollTrigger] = useState(0);

  // Scroll to top on view change
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' });
  }, [view, scrollTrigger]);

  // Load Topics
  useEffect(() => {
    const loadTopics = async () => {
      try {
        const res = await axios.get(`${API_URL}/topics`);
        const topicList = res.data.topics || [];
        // Add fallback if empty
        if (topicList.length === 0) throw new Error("Empty list");
        setTopics(topicList.map(t => ({ value: t, label: formatLabel(t) })));
      } catch (err) {
        console.warn("Backend unavailable, using fallbacks");
        const fallbacks = [
          "artificial_intelligence", "machine_learning", "data_science",
          "web_development", "blockchain", "cybersecurity", "devops",
          "digital_marketing", "mobile_development"
        ];
        setTopics(fallbacks.map(t => ({ value: t, label: formatLabel(t) })));
      } finally {
        setTopicLoading(false);
      }
    };
    loadTopics();
  }, []);

  const handleGenerate = async (e) => {
    e.preventDefault();
    if (!formData.name || !formData.topic) return;

    setLoading(true);
    try {
      // Send user profile to backend for personalized recommendations
      const res = await axios.post(`${API_URL}/recommend`, {
        user_id: null, // Let backend find similar user
        topic_context: formData.topic,
        n_recommendations: 12,
        age_group: formData.age,
        prior_experience: formData.experience,
        learning_goal: formData.goal
      });

      console.log('[DEBUG] Received recommendations:', res.data.recommendations.length);
      console.log('[DEBUG] Sample scores:', res.data.recommendations.slice(0, 3).map(r => r.score));

      setResults(res.data.recommendations);
      setCurrentUserId(res.data.user_id);
      setView('results');
    } catch (err) {
      console.error("Backend error:", err);
      alert(`Backend connection failed: ${err.message}. Please ensure the backend is running on ${API_URL}`);
    } finally {
      setLoading(false);
    }
  };

  const getIcon = (topic) => {
    const key = Object.keys(TOPIC_ICONS).find(k => topic.includes(k));
    const Icon = TOPIC_ICONS[key] || TOPIC_ICONS['default'];
    return <Icon className="w-6 h-6 mb-4 text-primary" />;
  };

  const handleFeedback = async (resourceId, type) => {
    try {
      await axios.post(`${API_URL}/feedback`, {
        user_id: currentUserId || 'anonymous',
        resource_id: resourceId,
        rating: type === 'like' ? 1 : -1
      });
      alert("Thanks for your feedback!");
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <AuroraBackground>
      <div className="relative w-full max-w-7xl mx-auto px-6 font-sans">
        {/* Transparent Header */}
        {/* Transparent Header */}
        <nav className="fixed top-0 left-0 right-0 z-50 flex items-center justify-between px-4 sm:px-8 py-4 sm:py-5 backdrop-blur-xl bg-background/80 border-b border-border/40 shadow-sm shadow-black/5">
          <div onClick={() => (window.location.href = "/")} className="flex items-center gap-1.5 sm:gap-2 select-none cursor-pointer">
            <div className="w-7 h-7 sm:w-8 sm:h-8 bg-primary rounded-full flex items-center justify-center text-primary-foreground font-serif italic font-bold shrink-0">P</div>
            <span className="font-serif text-base sm:text-xl font-medium tracking-tight text-foreground">Pathfinder</span>
          </div>

          <div className="flex items-center gap-2 sm:gap-4">
            <button
              onClick={() => setView('dashboard')}
              className="flex items-center gap-2 p-2 sm:px-4 sm:py-2 rounded-full hover:bg-muted/10 transition-colors border border-border text-sm font-medium text-foreground"
              title="Dashboard"
            >
              <BarChart className="w-4 h-4" />
              <span className="hidden sm:inline">Dashboard</span>
            </button>
            <button
              onClick={() => setView(view === 'users' ? 'profile' : 'users')}
              className="flex items-center gap-2 p-2 sm:px-4 sm:py-2 rounded-full hover:bg-muted/10 transition-colors border border-border text-sm font-medium text-foreground"
              title="Browse Users"
            >
              <Users className="w-4 h-4" />
              <span className="hidden sm:inline">{view === 'users' ? 'Back' : 'Browse Users'}</span>
            </button>
            <button
              onClick={toggleTheme}
              className="p-2 rounded-full hover:bg-muted/10 transition-colors border border-border text-foreground"
            >
              {theme === 'dark' ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
            </button>
          </div>
        </nav>

        {/* Main Content Area */}
        <main className="pt-36 pb-40 min-h-screen flex flex-col items-center justify-start overflow-x-hidden relative">
          <AnimatePresence mode="wait">

            {/* PROFILE VIEW */}
            {view === 'profile' && (
              <motion.div
                key="profile"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.3 }}
                className="w-full max-w-2xl relative"
              >
                {/* Profile Main Content */}
                <motion.div
                  initial={{ opacity: 0, y: 10 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.3 }}
                  className="text-center mb-32 relative z-10 pt-10"
                >
                  <h1 className="font-serif text-4xl sm:text-5xl md:text-6xl mb-6 text-foreground leading-[1.1]">
                    Knowledge, <br />
                    <motion.span
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: 0.5, duration: 0.8 }}
                      className="italic text-muted-foreground font-light"
                    >
                      curated.
                    </motion.span>
                  </h1>
                  <p className="text-lg text-muted-foreground/80 max-w-md mx-auto leading-relaxed">
                    Design a personalized learning curriculum tailored to your specific goals and experience level.
                  </p>
                  <motion.div
                    animate={{ y: [0, 10, 0] }}
                    transition={{ duration: 2, repeat: Infinity }}
                    className="mt-20 opacity-30 flex flex-col items-center gap-2"
                  >
                    <span className="text-[10px] tracking-[0.2em] uppercase font-bold">Scroll to begin</span>
                    <div className="w-[1px] h-12 bg-foreground"></div>
                  </motion.div>
                </motion.div>

                <form onSubmit={handleGenerate} className="space-y-12 relative z-10">
                  {/* Section 1: Identity */}
                  <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true, amount: 0.1 }}
                    transition={{ duration: 0.3 }}
                    className="space-y-6 pt-20"
                  >
                    <div className="flex items-center gap-4 text-xs font-bold tracking-widest uppercase text-muted-foreground/60 mb-8 border-b border-border pb-2">
                      <span>01. Profile</span>
                    </div>

                    <div className="grid gap-8">
                      <div className="space-y-2">
                        <label className="text-sm font-medium text-muted-foreground">Display Name</label>
                        <input
                          className="w-full p-3 sm:p-4 text-xl sm:text-2xl bg-transparent border-b border-border focus:border-primary focus:outline-none transition-colors placeholder:text-muted-foreground/20 font-serif"
                          placeholder="Type your name..."
                          value={formData.name}
                          onChange={e => setFormData({ ...formData, name: e.target.value })}
                        />
                      </div>

                      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                        <Select
                          placeholder="Select Age"
                          value={formData.age}
                          onChange={(v) => setFormData({ ...formData, age: v })}
                          options={STATIC_OPTIONS.ages.map(o => ({ label: o, value: o }))}
                        />
                        <Select
                          placeholder="Experience Level"
                          value={formData.experience}
                          onChange={(v) => setFormData({ ...formData, experience: v })}
                          options={STATIC_OPTIONS.experience.map(o => ({ label: o, value: o }))}
                        />
                      </div>
                    </div>
                  </motion.div>

                  {/* Section 2: Goals */}
                  <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true, amount: 0.1 }}
                    transition={{ duration: 0.3 }}
                    className="space-y-6 pt-20"
                  >
                    <div className="flex items-center gap-4 text-xs font-bold tracking-widest uppercase text-muted-foreground/60 mb-8 border-b border-border pb-2">
                      <span>02. Objective</span>
                    </div>

                    <div className="grid gap-8">
                      <Select
                        placeholder="Primary Goal"
                        value={formData.goal}
                        onChange={(v) => setFormData({ ...formData, goal: v })}
                        options={STATIC_OPTIONS.goals.map(o => ({ label: o, value: o }))}
                      />

                      <Select
                        placeholder="Target Discipline"
                        loading={topicLoading}
                        value={formData.topic}
                        onChange={(v) => setFormData({ ...formData, topic: v })}
                        options={topics}
                      />
                    </div>
                  </motion.div>

                  <motion.div
                    initial={{ opacity: 0, scale: 0.9 }}
                    whileInView={{ opacity: 1, scale: 1 }}
                    viewport={{ once: true }}
                    className="flex justify-center pt-20"
                  >
                    <button
                      type="submit"
                      disabled={loading || !formData.name || !formData.topic}
                      className="group relative inline-flex items-center justify-center px-10 py-5 text-xl font-medium text-background bg-foreground rounded-full overflow-hidden transition-all hover:scale-105 disabled:opacity-50 disabled:hover:scale-100"
                    >
                      {loading ? (
                        <Loader2 className="w-5 h-5 animate-spin mr-2" />
                      ) : (
                        <span className="flex items-center gap-2">
                          Generate Path <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
                        </span>
                      )}
                    </button>
                  </motion.div>
                </form>
              </motion.div>
            )}

            {/* RESULTS VIEW */}
            {view === 'results' && (
              <motion.div
                key="results"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.3 }}
                className="w-full"
              >
                <div className="flex flex-col md:flex-row justify-between items-center md:items-end mb-8 sm:mb-12 pb-6 border-b border-border gap-6">
                  <div className="text-center md:text-left">
                    <div className="text-[10px] sm:text-xs font-bold tracking-widest uppercase text-primary mb-2">Curriculum Generated</div>
                    <h2 className="font-serif text-3xl sm:text-4xl md:text-5xl leading-tight">{formatLabel(formData.topic)}</h2>
                  </div>
                  <button
                    onClick={() => setView('profile')}
                    className="w-full md:w-auto px-8 py-3 rounded-full border border-border hover:bg-foreground hover:text-background transition-all text-sm font-medium"
                  >
                    Configure New Path
                  </button>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {results.map((item, idx) => (
                    <motion.a
                      href={item.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      key={item.resource_id}
                      initial={{ opacity: 0, y: 10 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ delay: Math.min(idx * 0.05, 0.3) }}
                      className="group block p-5 sm:p-8 rounded-2xl bg-muted/5 border border-transparent hover:border-primary/20 hover:bg-muted/10 hover:shadow-2xl transition-all duration-500 relative overflow-hidden h-full"
                    >
                      <div className="absolute top-4 right-4 text-xs font-mono opacity-30">0{idx + 1}</div>

                      {getIcon(formData.topic)}

                      <h3 className="font-serif text-2xl mb-3 group-hover:underline decoration-1 underline-offset-4">{item.title}</h3>

                      {item.reasoning && (
                        <p className="text-sm text-muted-foreground mb-4 italic">
                          💡 {item.reasoning}
                        </p>
                      )}

                      <div className="flex items-center gap-2 mb-6">
                        <span className={`px-2 py-1 rounded text-xs font-medium uppercase tracking-wider ${item.difficulty === 'Beginner' ? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300' :
                          item.difficulty === 'Intermediate' ? 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300' :
                            'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-300'
                          }`}>
                          {item.difficulty}
                        </span>
                        <span className="text-xs text-muted-foreground">• Match: {(item.score * 100).toFixed(0)}%</span>
                      </div>

                      <div className="space-y-2">
                        {Object.keys(item.explanation || {}).slice(0, 3).map(key => (
                          <div key={key} className="flex items-center gap-2 text-xs text-muted-foreground group-hover:text-foreground transition-colors">
                            <Check className="w-3 h-3" /> {key}
                          </div>
                        ))}

                      </div>

                      <div className="flex gap-2 mt-4 pt-4 border-t border-border/10">
                        <button onClick={(e) => { e.preventDefault(); handleFeedback(item.resource_id, 'like'); }} className="p-2 hover:bg-green-500/10 hover:text-green-500 rounded-full transition-colors z-20 relative">
                          <ThumbsUp className="w-4 h-4" />
                        </button>
                        <button onClick={(e) => { e.preventDefault(); handleFeedback(item.resource_id, 'dislike'); }} className="p-2 hover:bg-red-500/10 hover:text-red-500 rounded-full transition-colors z-20 relative">
                          <ThumbsDown className="w-4 h-4" />
                        </button>
                      </div>

                      <div className="absolute bottom-4 right-4 opacity-0 group-hover:opacity-100 transition-opacity transform translate-y-2 group-hover:translate-y-0 text-primary">
                        <ArrowRight className="w-5 h-5" />
                      </div>
                    </motion.a>
                  ))}
                </div>
              </motion.div>
            )}

            {/* USER PROFILES VIEW */}
            {view === 'users' && (
              <motion.div
                key="users"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.3 }}
                className="w-full"
              >
                <UserProfiles onBack={() => setView('profile')} />
              </motion.div>
            )}

            {/* DASHBOARD VIEW */}
            {view === 'dashboard' && (
              <motion.div
                key="dashboard"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -10 }}
                transition={{ duration: 0.3 }}
                className="w-full"
              >
                <Dashboard onBack={() => setView('profile')} />
              </motion.div>
            )}

          </AnimatePresence>


        </main>
      </div>
    </AuroraBackground>
  );
};

/* --- Root App Wrapper --- */
const App = () => {
  return (
    <HeroUIProvider>
      <PathFinder />
    </HeroUIProvider>
  );
};

export default App;
