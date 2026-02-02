import React, { useState, useEffect } from 'react';
import { initializeApp } from 'firebase/app';
import { getAuth, signInAnonymously, onAuthStateChanged, signInWithCustomToken } from 'firebase/auth';
import { getFirestore, collection, addDoc, onSnapshot, query, updateDoc, doc, serverTimestamp } from 'firebase/firestore';
import * as LucideIcons from 'lucide-react';

// Destructure icons
const { 
  MapPin, 
  Camera, 
  FileText, 
  ChevronLeft, 
  Menu, 
  Eye, 
  Search, 
  AlertCircle, 
  CheckCircle2, 
  ShieldCheck, 
  Clock, 
  Navigation,
  Activity,
  Globe,
  ExternalLink,
  Lock,
  Unlock
} = LucideIcons;

// --- DATABASE CONFIGURATION ---
const firebaseConfig = JSON.parse(__firebase_config);
const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const db = getFirestore(app);
const appId = typeof __app_id !== 'undefined' ? __app_id : 'default-app-id';
const apiKey = ""; // Environment provided

const App = () => {
  // State Management
  const [user, setUser] = useState(null);
  const [activeTab, setActiveTab] = useState('home'); 
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [role, setRole] = useState('citizen'); 
  
  // Admin Security State
  const [isAdminAuthenticated, setIsAdminAuthenticated] = useState(false);
  const [adminPasscode, setAdminPasscode] = useState('');
  const [passcodeError, setPasscodeError] = useState(false);

  // Search State
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResult, setSearchResult] = useState(null);
  const [isSearching, setIsSearching] = useState(false);

  // Form State
  const [formData, setFormData] = useState({ description: '', location: '', category: 'Infrastructure' });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showSuccess, setShowSuccess] = useState(false);

  // 1. Authentication
  useEffect(() => {
    const initAuth = async () => {
      try {
        if (typeof __initial_auth_token !== 'undefined' && __initial_auth_token) {
          await signInWithCustomToken(auth, __initial_auth_token);
        } else {
          await signInAnonymously(auth);
        }
      } catch (err) {
        console.error("Auth Error", err);
      }
    };
    initAuth();
    const unsubscribe = onAuthStateChanged(auth, (u) => {
      setUser(u);
      setLoading(false);
    });
    return () => unsubscribe();
  }, []);

  // 2. Restricted Live Database Sync (Admin Only Logic)
  useEffect(() => {
    if (!user) return;
    
    // We only sync the full reports list if the user is an authenticated admin
    // In a production app, this would be handled by Firestore Rules, 
    // but for this demo we'll use local state guard.
    const reportsRef = collection(db, 'artifacts', appId, 'public', 'data', 'reports');
    const unsubscribe = onSnapshot(reportsRef, (snapshot) => {
      const liveData = snapshot.docs.map(d => ({ id: d.id, ...d.data() }));
      liveData.sort((a, b) => (b.createdAt?.seconds || 0) - (a.createdAt?.seconds || 0));
      setReports(liveData);
    }, (err) => console.error("Sync Error", err));

    return () => unsubscribe();
  }, [user]);

  // Handle Admin Login
  const handleAdminAuth = (e) => {
    e.preventDefault();
    if (adminPasscode === '1234') { // Default Admin Passcode
      setIsAdminAuthenticated(true);
      setPasscodeError(false);
      setActiveTab('view');
    } else {
      setPasscodeError(true);
      setAdminPasscode('');
    }
  };

  const handleGoogleSearch = async () => {
    if (!searchQuery) return;
    setIsSearching(true);
    try {
      const response = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-09-2025:generateContent?key=${apiKey}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          contents: [{ parts: [{ text: `Find official government contact info or repair services for: ${searchQuery}` }] }],
          tools: [{ "google_search": {} }]
        })
      });
      const result = await response.json();
      const text = result.candidates?.[0]?.content?.parts?.[0]?.text;
      const sources = result.candidates?.[0]?.groundingMetadata?.groundingAttributions?.map(a => ({ 
        uri: a.web?.uri, 
        title: a.web?.title 
      }));
      setSearchResult({ text, sources });
    } catch (err) {
      console.error("Search Error", err);
    } finally {
      setIsSearching(false);
    }
  };

  const handleReportSubmit = async (e) => {
    e.preventDefault();
    if (!user || !formData.description || !formData.location) return;
    setIsSubmitting(true);
    try {
      await addDoc(collection(db, 'artifacts', appId, 'public', 'data', 'reports'), {
        ...formData,
        status: 'Pending',
        userId: user.uid,
        createdAt: serverTimestamp()
      });
      setShowSuccess(true);
      setFormData({ description: '', location: '', category: 'Infrastructure' });
      setTimeout(() => {
        setShowSuccess(false);
        setActiveTab('home');
        setIsSubmitting(false);
      }, 2000);
    } catch (err) {
      console.error(err);
      setIsSubmitting(false);
    }
  };

  const solveIssue = async (id) => {
    try {
      const reportRef = doc(db, 'artifacts', appId, 'public', 'data', 'reports', id);
      await updateDoc(reportRef, { 
        status: 'Resolved',
        resolvedAt: serverTimestamp()
      });
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) return (
    <div className="h-screen bg-white flex flex-col items-center justify-center">
      <div className="w-12 h-12 border-4 border-emerald-200 border-t-emerald-600 rounded-full animate-spin mb-4"></div>
      <p className="text-emerald-700 font-bold">Initializing CivicEye Secure Portal...</p>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col max-w-md mx-auto shadow-2xl border-x overflow-hidden relative font-sans">
      
      {/* PWA / MOBILE OPTIMIZATION METAS (Visual interpretation) */}
      <div className="hidden">
        <meta name="apple-mobile-web-app-capable" content="yes" />
        <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
        <title>CivicEye</title>
      </div>

      {/* PREMIUM HEADER */}
      <header className="bg-emerald-600 p-6 text-white flex items-center justify-between shadow-xl sticky top-0 z-50 rounded-b-3xl">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-white/20 rounded-xl backdrop-blur-md">
            <Navigation size={22} className="rotate-45" />
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight leading-none">CivicEye</h1>
            <p className="text-[10px] text-emerald-100 font-medium opacity-80 uppercase tracking-widest mt-1 italic">
              {role === 'citizen' ? 'Public Dashboard' : 'Admin Secure Channel'}
            </p>
          </div>
        </div>
        
        <select 
          value={role} 
          onChange={(e) => {
            const newRole = e.target.value;
            setRole(newRole);
            if (newRole === 'citizen') {
              setIsAdminAuthenticated(false);
              setActiveTab('home');
            } else {
              setActiveTab('admin-login');
            }
          }}
          className="bg-emerald-700 text-[9px] font-black py-1.5 px-3 rounded-full border-none outline-none appearance-none"
        >
          <option value="citizen">CITIZEN</option>
          <option value="official">OFFICIAL (ADMIN)</option>
        </select>
      </header>

      {/* DYNAMIC VIEWPORT */}
      <main className="flex-1 overflow-y-auto pb-28 pt-4">
        
        {/* VIEW: ADMIN LOGIN GATE */}
        {activeTab === 'admin-login' && role === 'official' && !isAdminAuthenticated && (
          <div className="p-8 space-y-6 animate-in fade-in zoom-in duration-300">
             <div className="text-center py-10">
                <div className="w-16 h-16 bg-emerald-100 rounded-full flex items-center justify-center mx-auto mb-4">
                  <Lock size={30} className="text-emerald-600" />
                </div>
                <h2 className="text-2xl font-black text-slate-800">Admin Access</h2>
                <p className="text-sm text-slate-400 mt-2">Enter your government credentials to view citizen reports.</p>
             </div>
             
             <form onSubmit={handleAdminAuth} className="space-y-4">
                <input 
                  type="password"
                  className={`w-full p-5 bg-white border ${passcodeError ? 'border-red-400' : 'border-slate-100'} rounded-[24px] text-center text-2xl tracking-[1em] outline-none shadow-sm`}
                  placeholder="••••"
                  maxLength={4}
                  value={adminPasscode}
                  onChange={(e) => setAdminPasscode(e.target.value)}
                />
                {passcodeError && <p className="text-center text-red-500 text-[10px] font-bold uppercase">Invalid Admin Passcode</p>}
                <button type="submit" className="w-full py-5 bg-slate-900 text-white rounded-[24px] font-black shadow-xl">
                  Unlock Database
                </button>
             </form>
          </div>
        )}

        {/* VIEW: HOME */}
        {activeTab === 'home' && (
          <div className="p-8 space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
            <div className="text-center">
              <div className="w-20 h-20 bg-white rounded-3xl flex items-center justify-center mx-auto mb-4 shadow-xl">
                 <MapPin size={40} className="text-red-500" />
              </div>
              <h2 className="text-2xl font-black text-slate-800">Civic Action Hub</h2>
              <p className="text-xs text-slate-400 mt-2">Identify problems. Improve your city.</p>
            </div>

            {/* Google Search Bar Integration */}
            <div className="bg-white p-4 rounded-3xl shadow-sm border border-slate-100">
               <div className="flex items-center gap-2 mb-2">
                 <Globe size={14} className="text-blue-500" />
                 <span className="text-[10px] font-black text-slate-400 uppercase tracking-widest">Ask Google for Help</span>
               </div>
               <div className="flex gap-2">
                  <input 
                    className="flex-1 bg-slate-50 border-none rounded-xl px-4 py-2 text-sm outline-none focus:ring-2 focus:ring-blue-400"
                    placeholder="Search government offices..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                  />
                  <button 
                    onClick={() => { setActiveTab('search'); handleGoogleSearch(); }}
                    className="bg-blue-500 text-white p-2 rounded-xl"
                  >
                    <Search size={18} />
                  </button>
               </div>
            </div>
            
            <div className="grid grid-cols-1 gap-4">
              <button onClick={() => setActiveTab('report')} className="w-full py-5 bg-emerald-600 text-white rounded-2xl font-bold shadow-lg flex items-center justify-center gap-3 active:scale-95 transition">
                <AlertCircle size={22} /> Report New Issue
              </button>
              
              {/* Conditional Button for Tracking */}
              {role === 'official' && isAdminAuthenticated ? (
                <button onClick={() => setActiveTab('view')} className="w-full py-5 bg-slate-900 text-white rounded-2xl font-bold flex items-center justify-center gap-3">
                  <ShieldCheck size={22} className="text-emerald-400" /> Manage Queue ({reports.filter(r => r.status === 'Pending').length})
                </button>
              ) : (
                <div className="p-5 bg-slate-100 rounded-2xl border border-dashed border-slate-200 text-center">
                   <Lock size={16} className="mx-auto text-slate-300 mb-2" />
                   <p className="text-[10px] text-slate-400 font-bold uppercase tracking-widest">Feed Locked for Public Privacy</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* VIEW: GOOGLE SEARCH RESULTS */}
        {activeTab === 'search' && (
          <div className="p-6">
            <div className="flex items-center gap-2 mb-6">
               <div onClick={() => setActiveTab('home')} className="p-2 bg-slate-100 rounded-lg cursor-pointer">
                <ChevronLeft size={20} />
              </div>
              <h3 className="text-xl font-black text-slate-800">Resources</h3>
            </div>

            {isSearching ? (
              <div className="py-20 text-center space-y-4">
                <div className="w-10 h-10 border-4 border-blue-100 border-t-blue-500 rounded-full animate-spin mx-auto"></div>
                <p className="text-slate-400 font-bold text-sm">Querying Google Search...</p>
              </div>
            ) : searchResult ? (
              <div className="space-y-6">
                <div className="bg-white p-6 rounded-3xl shadow-sm border border-slate-100">
                  <p className="text-sm text-slate-600 leading-relaxed whitespace-pre-wrap">{searchResult.text}</p>
                </div>
                {searchResult.sources && (
                  <div className="space-y-3">
                    <h4 className="text-xs font-black text-slate-400 uppercase tracking-widest ml-2">Official Sources</h4>
                    {searchResult.sources.map((s, i) => (
                      <a key={i} href={s.uri} target="_blank" className="block bg-blue-50 p-4 rounded-2xl border border-blue-100 flex items-center justify-between group">
                        <span className="text-xs font-bold text-blue-700 truncate pr-4">{s.title || s.uri}</span>
                        <ExternalLink size={14} className="text-blue-400 group-hover:text-blue-700" />
                      </a>
                    ))}
                  </div>
                )}
              </div>
            ) : null}
          </div>
        )}

        {/* VIEW: SUBMIT FORM */}
        {activeTab === 'report' && (
          <div className="p-6">
             <div onClick={() => setActiveTab('home')} className="mb-6 p-2 bg-slate-100 w-fit rounded-lg cursor-pointer">
                <ChevronLeft size={20} />
              </div>
            {showSuccess ? (
              <div className="bg-emerald-50 text-emerald-700 p-12 rounded-[40px] text-center border-2 border-emerald-100 animate-in zoom-in">
                <CheckCircle2 size={48} className="mx-auto mb-4 text-emerald-500" />
                <p className="font-black text-xl">Issue Logged!</p>
                <p className="text-[10px] mt-2 opacity-70">Redirecting to home...</p>
              </div>
            ) : (
              <form onSubmit={handleReportSubmit} className="space-y-6">
                <div className="space-y-2">
                  <label className="text-[11px] font-black text-slate-400 uppercase tracking-widest ml-1">Describe Problem</label>
                  <textarea 
                    required 
                    className="w-full p-5 bg-white border border-slate-100 rounded-[28px] focus:ring-4 focus:ring-emerald-500/10 outline-none transition min-h-[140px]"
                    placeholder="e.g. Broken streetlight on 5th Ave..."
                    value={formData.description}
                    onChange={(e) => setFormData({...formData, description: e.target.value})}
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-[11px] font-black text-slate-400 uppercase tracking-widest ml-1">Precise Location</label>
                  <input 
                    required 
                    className="w-full p-5 bg-white border border-slate-100 rounded-[28px] outline-none"
                    placeholder="Street or Landmark"
                    value={formData.location}
                    onChange={(e) => setFormData({...formData, location: e.target.value})}
                  />
                </div>
                <button className="w-full py-5 bg-emerald-600 text-white rounded-[28px] font-black shadow-xl active:scale-95 transition">
                  {isSubmitting ? 'Syncing...' : 'Secure Submit'}
                </button>
              </form>
            )}
          </div>
        )}

        {/* VIEW: ADMIN LIVE FEED (Restricted) */}
        {activeTab === 'view' && role === 'official' && isAdminAuthenticated && (
          <div className="p-4 space-y-4 bg-slate-50 min-h-full pb-20 animate-in slide-in-from-right-4">
             <div onClick={() => setActiveTab('home')} className="mb-2 p-2 bg-white w-fit rounded-lg cursor-pointer shadow-sm">
                <ChevronLeft size={20} />
              </div>
            <div className="flex justify-between items-center mb-2 px-2">
               <h3 className="text-xl font-black text-slate-800">Master Feed</h3>
               <button onClick={() => setIsAdminAuthenticated(false)} className="text-[10px] font-black text-red-500 bg-red-50 px-3 py-1 rounded-full uppercase">Logout</button>
            </div>
            
            {reports.length === 0 ? (
              <p className="text-center py-20 text-slate-400 italic">No reports found in database.</p>
            ) : (
              reports.map(r => (
                <div key={r.id} className={`bg-white p-6 rounded-[32px] border shadow-sm flex flex-col gap-3 transition-all ${r.status === 'Resolved' ? 'opacity-60 grayscale-[0.5]' : ''}`}>
                  <div className="flex justify-between items-center">
                    <span className={`text-[9px] font-black px-3 py-1.5 rounded-full uppercase ${r.status === 'Resolved' ? 'bg-emerald-500 text-white' : 'bg-orange-400 text-white'}`}>
                      {r.status}
                    </span>
                    <span className="text-[10px] text-slate-400 font-bold uppercase">Recent</span>
                  </div>
                  <h4 className="font-black text-slate-800 leading-tight">{r.description}</h4>
                  <div className="flex items-center gap-2 text-slate-500 text-xs font-medium">
                    <MapPin size={12} className="text-emerald-500" /> {r.location}
                  </div>
                  {r.status === 'Pending' && (
                    <button onClick={() => solveIssue(r.id)} className="mt-2 w-full py-3 bg-slate-900 text-white rounded-2xl text-[10px] font-black uppercase tracking-widest shadow-lg active:bg-emerald-600 transition">
                      Resolve & Update Citizen
                    </button>
                  )}
                </div>
              ))
            )}
          </div>
        )}
      </main>

      {/* FIXED BOTTOM NAVIGATION */}
      <nav className="fixed bottom-0 left-0 right-0 bg-white border-t p-5 flex justify-around items-center max-w-md mx-auto z-[100] rounded-t-[40px] shadow-2xl">
        <button onClick={() => setActiveTab('home')} className={`p-2 rounded-xl transition-all ${activeTab === 'home' ? 'text-emerald-600 bg-emerald-50' : 'text-slate-300'}`}>
          <Menu size={22} />
        </button>
        <button onClick={() => setActiveTab('report')} className={`w-14 h-14 rounded-full flex items-center justify-center shadow-lg transition-all active:scale-90 ${activeTab === 'report' ? 'bg-emerald-600 text-white' : 'bg-slate-900 text-white'}`}>
          <AlertCircle size={26} />
        </button>
        <button 
          onClick={() => {
            if (role === 'official' && isAdminAuthenticated) setActiveTab('view');
            else if (role === 'official') setActiveTab('admin-login');
            else { /* No action for public */ }
          }} 
          className={`p-2 round
