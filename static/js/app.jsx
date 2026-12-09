const { useState, useEffect, useRef } = React;

// Simple Icon component wrapper for Lucide icons
function Icon({ name, size = 20, className = "" }) {
    useEffect(() => {
        if (window.lucide) {
            window.lucide.createIcons();
        }
    }, [name, size, className]);

    return <i data-lucide={name} style={{ width: size, height: size }} className={`inline-block align-middle ${className}`}></i>;
}

// Fallback high-res image handler if any image link fails
const FALLBACK_IMAGE = "https://images.unsplash.com/photo-1618005182384-a83a8bd57fbe?auto=format&fit=crop&w=1000&q=80";
const handleImgError = (e) => {
    e.target.onerror = null;
    e.target.src = FALLBACK_IMAGE;
};

function App() {
    const [activeTab, setActiveTab] = useState('feed'); // feed, explore, reels, messages, notifications, profile, schema, lab
    const [currentUser, setCurrentUser] = useState(null);
    const [allUsers, setAllUsers] = useState([]);
    const [dbStatus, setDbStatus] = useState({ connected: false, loading: true });
    const [dbModalOpen, setDbModalOpen] = useState(false);
    const [createPostOpen, setCreatePostOpen] = useState(false);
    const [createStoryOpen, setCreateStoryOpen] = useState(false);
    const [selectedStory, setSelectedStory] = useState(null);

    // Fetch initial user and DB status
    useEffect(() => {
        loadCurrentUser();
        loadAllUsers();
        checkDbStatus();
    }, []);

    const loadCurrentUser = async () => {
        try {
            const res = await fetch('/api/auth/current');
            const data = await res.json();
            if (data.success) setCurrentUser(data.user);
        } catch (e) {
            console.error(e);
        }
    };

    const loadAllUsers = async () => {
        try {
            const res = await fetch('/api/auth/users');
            const data = await res.json();
            if (data.success) setAllUsers(data.users);
        } catch (e) {
            console.error(e);
        }
    };

    const checkDbStatus = async () => {
        try {
            const res = await fetch('/api/system/status');
            const data = await res.json();
            setDbStatus({
                connected: data.connection?.connected || false,
                loading: false,
                info: data.connection,
                tableCount: data.table_count || 0,
                triggerCount: data.trigger_count || 0
            });
        } catch (e) {
            setDbStatus({ connected: false, loading: false, error: e.message });
        }
    };

    const switchUser = async (userId) => {
        try {
            await fetch(`/api/auth/switch/${userId}`, { method: 'POST' });
            await loadCurrentUser();
        } catch (e) {
            console.error(e);
        }
    };

    return (
        <div className="flex min-h-screen bg-igDark text-gray-100">
            {/* LEFT NAVIGATION SIDEBAR */}
            <aside className="w-64 border-r border-igBorder flex flex-col justify-between fixed h-screen bg-igDark z-20">
                <div className="p-5 space-y-6">
                    {/* Brand */}
                    <div className="flex items-center space-x-3 cursor-pointer" onClick={() => setActiveTab('feed')}>
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-yellow-400 via-pink-600 to-purple-600 flex items-center justify-center shadow-lg shadow-pink-600/30">
                            <Icon name="camera" size={22} className="text-white" />
                        </div>
                        <div>
                            <h1 className="text-xl font-extrabold tracking-tight bg-gradient-to-r from-pink-400 via-rose-400 to-amber-300 bg-clip-text text-transparent">InstaDB</h1>
                            <span className="text-[10px] font-semibold text-gray-400 tracking-wider uppercase block">CS207 DBMS • IIT Indore</span>
                        </div>
                    </div>

                    {/* Nav Links */}
                    <nav className="space-y-1.5">
                        {[
                            { id: 'feed', label: 'Feed', icon: 'home' },
                            { id: 'explore', label: 'Explore & Search', icon: 'compass' },
                            { id: 'reels', label: 'Reels', icon: 'film' },
                            { id: 'messages', label: 'Messages', icon: 'message-square' },
                            { id: 'notifications', label: 'Notifications', icon: 'heart' },
                            { id: 'profile', label: 'My Profile', icon: 'user' },
                            { id: 'schema', label: 'ER Schema (20 Tables)', icon: 'database' },
                            { id: 'lab', label: 'SQL & Transactions Lab', icon: 'cpu', special: true, badge: 'VIVA' }
                        ].map(item => (
                            <button
                                key={item.id}
                                onClick={() => setActiveTab(item.id)}
                                className={`w-full flex items-center space-x-3.5 px-4 py-3 rounded-xl text-sm font-semibold transition-all ${
                                    activeTab === item.id
                                        ? item.special 
                                            ? 'bg-gradient-to-r from-purple-600 to-pink-600 text-white shadow-md shadow-pink-600/30'
                                            : 'bg-gray-800 text-white shadow-sm'
                                        : item.special
                                            ? 'text-pink-400 hover:bg-pink-950/30 hover:text-pink-300'
                                            : 'text-gray-400 hover:bg-gray-800/60 hover:text-gray-200'
                                }`}
                            >
                                <Icon name={item.icon} size={20} />
                                <span>{item.label}</span>
                                {item.badge && <span className="ml-auto text-[9px] bg-pink-500/20 text-pink-300 px-1.5 py-0.5 rounded font-mono font-bold">{item.badge}</span>}
                            </button>
                        ))}
                    </nav>

                    {/* Create Post Button */}
                    <button
                        onClick={() => setCreatePostOpen(true)}
                        className="w-full flex items-center justify-center space-x-2 py-3 px-4 rounded-xl bg-gradient-to-r from-igBlue to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white font-bold text-sm shadow-md shadow-blue-500/25 transition-all"
                    >
                        <Icon name="plus-circle" size={18} />
                        <span>Create Post</span>
                    </button>
                </div>

                {/* Bottom User & Connection Info */}
                <div className="p-4 border-t border-igBorder space-y-3">
                    {/* Database Status Button */}
                    <button
                        onClick={() => setDbModalOpen(true)}
                        className={`w-full flex items-center justify-between p-2.5 rounded-lg text-xs font-medium border transition-colors ${
                            dbStatus.connected
                                ? 'bg-emerald-950/30 border-emerald-800/50 text-emerald-300'
                                : 'bg-amber-950/30 border-amber-800/50 text-amber-300'
                        }`}
                    >
                        <div className="flex items-center space-x-2">
                            <span className={`w-2.5 h-2.5 rounded-full ${dbStatus.connected ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`}></span>
                            <span>{dbStatus.connected ? 'MySQL 8.0 Live' : 'MySQL Simulation'}</span>
                        </div>
                        <Icon name="settings" size={15} />
                    </button>

                    {/* Active User Switcher */}
                    {currentUser && (
                        <div className="bg-gray-900 p-2.5 rounded-xl border border-gray-800 flex items-center justify-between">
                            <div className="flex items-center space-x-2.5 min-w-0">
                                <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-purple-500 to-pink-500 flex items-center justify-center font-bold text-xs uppercase flex-shrink-0">
                                    {currentUser.username[0]}
                                </div>
                                <div className="min-w-0">
                                    <div className="text-xs font-bold text-white truncate flex items-center space-x-1">
                                        <span>@{currentUser.username}</span>
                                        {currentUser.is_verified && <Icon name="check-circle" size={12} className="text-blue-400" />}
                                    </div>
                                    <p className="text-[10px] text-gray-400 truncate">{currentUser.full_name}</p>
                                </div>
                            </div>
                            <select
                                className="bg-gray-800 text-[11px] text-gray-300 rounded px-1.5 py-1 border border-gray-700 outline-none cursor-pointer"
                                value={currentUser.user_id}
                                onChange={(e) => switchUser(Number(e.target.value))}
                            >
                                {allUsers.map(u => (
                                    <option key={u.user_id} value={u.user_id}>@{u.username}</option>
                                ))}
                            </select>
                        </div>
                    )}
                </div>
            </aside>

            {/* MAIN CONTENT AREA */}
            <main className="ml-64 flex-1 p-6 max-w-6xl mx-auto">
                {activeTab === 'feed' && (
                    <FeedView
                        currentUser={currentUser}
                        onOpenStory={(s) => setSelectedStory(s)}
                        onCreateStory={() => setCreateStoryOpen(true)}
                    />
                )}
                {activeTab === 'explore' && <ExploreView currentUser={currentUser} />}
                {activeTab === 'reels' && <ReelsView currentUser={currentUser} />}
                {activeTab === 'messages' && <MessagesView currentUser={currentUser} allUsers={allUsers} />}
                {activeTab === 'notifications' && <NotificationsView currentUser={currentUser} />}
                {activeTab === 'profile' && <ProfileView currentUser={currentUser} onUserUpdated={loadCurrentUser} />}
                {activeTab === 'schema' && <SchemaVisualizerView />}
                {activeTab === 'lab' && <VivaLabView />}
            </main>

            {/* MODALS */}
            {createPostOpen && (
                <CreatePostModal
                    onClose={() => setCreatePostOpen(false)}
                    onCreated={() => { setCreatePostOpen(false); setActiveTab('feed'); }}
                />
            )}
            {createStoryOpen && (
                <CreateStoryModal
                    onClose={() => setCreateStoryOpen(false)}
                    onCreated={() => { setCreateStoryOpen(false); }}
                />
            )}
            {selectedStory && (
                <StoryViewerModal
                    story={selectedStory}
                    onClose={() => setSelectedStory(null)}
                />
            )}
            {dbModalOpen && (
                <DbConfigModal
                    onClose={() => setDbModalOpen(false)}
                    onUpdated={checkDbStatus}
                    dbStatus={dbStatus}
                />
            )}
        </div>
    );
}

// =====================================================================
// 1. FEED VIEW (Stories Bar, Posts Feed, Threaded Comments)
// =====================================================================
function FeedView({ currentUser, onOpenStory, onCreateStory }) {
    const [posts, setPosts] = useState([]);
    const [stories, setStories] = useState([]);
    const [loading, setLoading] = useState(true);

    const loadFeed = async () => {
        try {
            const [pRes, sRes] = await Promise.all([
                fetch('/api/feed'),
                fetch('/api/feed/stories')
            ]);
            const pData = await pRes.json();
            const sData = await sRes.json();
            if (pData.success) setPosts(pData.posts);
            if (sData.success) setStories(sData.stories);
        } catch (e) {
            console.error(e);
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        loadFeed();
    }, [currentUser]);

    const handleLikeToggle = async (postId) => {
        try {
            const res = await fetch(`/api/interactions/like/post/${postId}`, { method: 'POST' });
            const data = await res.json();
            if (data.success) {
                setPosts(prev => prev.map(p => {
                    if (p.post_id === postId) {
                        return { ...p, has_liked: data.liked, like_count: data.like_count };
                    }
                    return p;
                }));
            }
        } catch (e) {
            console.error(e);
        }
    };

    const handleSaveToggle = async (postId) => {
        try {
            const res = await fetch(`/api/interactions/save/post/${postId}`, { method: 'POST' });
            const data = await res.json();
            if (data.success) {
                setPosts(prev => prev.map(p => {
                    if (p.post_id === postId) {
                        return { ...p, has_saved: data.saved };
                    }
                    return p;
                }));
            }
        } catch (e) {
            console.error(e);
        }
    };

    return (
        <div className="max-w-xl mx-auto space-y-6">
            {/* STORIES TRAY */}
            <div className="glass-panel p-4 rounded-2xl flex items-center space-x-4 overflow-x-auto">
                {/* Add Story Button */}
                <div className="flex flex-col items-center space-y-1.5 cursor-pointer flex-shrink-0" onClick={onCreateStory}>
                    <div className="w-16 h-16 rounded-full border-2 border-dashed border-gray-600 flex items-center justify-center hover:border-pink-500 transition-colors">
                        <Icon name="plus" size={24} className="text-pink-400" />
                    </div>
                    <span className="text-[11px] font-medium text-gray-400">Add Story</span>
                </div>

                {stories.map(s => {
                    const ringClass = s.has_viewed ? 'story-ring-viewed' : (s.visibility === 'close_friends' ? 'story-ring-cf' : 'story-ring-active');
                    return (
                        <div
                            key={s.story_id}
                            className="flex flex-col items-center space-y-1.5 cursor-pointer flex-shrink-0 group"
                            onClick={() => onOpenStory(s)}
                        >
                            <div className={ringClass}>
                                <div className="w-14 h-14 rounded-full bg-gray-900 border-2 border-igDark overflow-hidden flex items-center justify-center">
                                    <img src={s.media_url} onError={handleImgError} className="w-full h-full object-cover group-hover:scale-110 transition-transform" />
                                </div>
                            </div>
                            <span className="text-[11px] font-medium text-gray-300 truncate w-16 text-center">
                                {s.username}
                            </span>
                        </div>
                    );
                })}
            </div>

            {/* POSTS FEED */}
            {loading ? (
                <div className="text-center py-12 text-gray-400 text-sm">Loading feed...</div>
            ) : posts.length === 0 ? (
                <div className="glass-panel p-8 rounded-2xl text-center space-y-2">
                    <Icon name="image" size={32} className="text-gray-500 mx-auto" />
                    <h3 className="font-bold text-gray-300">No posts in feed</h3>
                    <p className="text-xs text-gray-400">Follow users or publish your first carousel or reel!</p>
                </div>
            ) : (
                posts.map(post => (
                    <PostCard
                        key={post.post_id}
                        post={post}
                        currentUser={currentUser}
                        onLike={() => handleLikeToggle(post.post_id)}
                        onSave={() => handleSaveToggle(post.post_id)}
                    />
                ))
            )}
        </div>
    );
}

// Feed Video Player for Home Section
function FeedVideoPlayer({ src }) {
    const videoRef = useRef(null);
    const [isPlaying, setIsPlaying] = useState(false);
    const [isMuted, setIsMuted] = useState(true);

    const togglePlay = () => {
        if (!videoRef.current) return;
        if (videoRef.current.paused) {
            videoRef.current.play().then(() => setIsPlaying(true)).catch(() => {});
        } else {
            videoRef.current.pause();
            setIsPlaying(false);
        }
    };

    const toggleMute = (e) => {
        e.stopPropagation();
        if (!videoRef.current) return;
        videoRef.current.muted = !videoRef.current.muted;
        setIsMuted(videoRef.current.muted);
    };

    return (
        <div className="relative w-full h-full cursor-pointer bg-black flex items-center justify-center group" onClick={togglePlay}>
            <video
                ref={videoRef}
                src={src}
                loop
                playsInline
                preload="metadata"
                className="w-full h-full object-cover"
                onPlay={() => setIsPlaying(true)}
                onPause={() => setIsPlaying(false)}
            />
            {/* Play Button Overlay */}
            {!isPlaying && (
                <div className="absolute inset-0 flex items-center justify-center bg-black/40 pointer-events-none group-hover:bg-black/50 transition-colors">
                    <div className="w-16 h-16 rounded-full bg-white/25 backdrop-blur-md flex items-center justify-center text-white shadow-xl hover:scale-105 transition-transform">
                        <Icon name="play" size={32} className="translate-x-0.5" />
                    </div>
                </div>
            )}
            {/* Audio Mute/Unmute */}
            <button
                onClick={toggleMute}
                className="absolute bottom-3 right-3 w-8 h-8 rounded-full bg-black/70 backdrop-blur text-white flex items-center justify-center hover:bg-black/90 transition-colors z-10"
                title={isMuted ? "Unmute" : "Mute"}
            >
                <Icon name={isMuted ? "volume-x" : "volume-2"} size={16} />
            </button>
            <div className="absolute top-3 left-3 flex items-center space-x-1.5 bg-black/60 backdrop-blur px-2.5 py-1 rounded-full text-[10px] text-white font-medium">
                <Icon name="film" size={12} className="text-pink-400" />
                <span>Video</span>
            </div>
        </div>
    );
}

// Reel Video Player for Immersive Vertical Reels
function ReelVideoPlayer({ src }) {
    const videoRef = useRef(null);
    const [isMuted, setIsMuted] = useState(true);
    const [isPlaying, setIsPlaying] = useState(true);

    useEffect(() => {
        if (videoRef.current) {
            videoRef.current.defaultMuted = true;
            videoRef.current.muted = true;
            const playPromise = videoRef.current.play();
            if (playPromise !== undefined) {
                playPromise
                    .then(() => setIsPlaying(true))
                    .catch(() => setIsPlaying(false));
            }
        }
    }, [src]);

    const togglePlay = () => {
        if (!videoRef.current) return;
        if (videoRef.current.paused) {
            videoRef.current.play().then(() => setIsPlaying(true)).catch(() => {});
        } else {
            videoRef.current.pause();
            setIsPlaying(false);
        }
    };

    const toggleMute = (e) => {
        e.stopPropagation();
        if (!videoRef.current) return;
        videoRef.current.muted = !videoRef.current.muted;
        setIsMuted(videoRef.current.muted);
    };

    return (
        <div className="relative w-full h-full cursor-pointer" onClick={togglePlay}>
            <video
                ref={videoRef}
                src={src}
                loop
                playsInline
                preload="auto"
                className="w-full h-full object-cover"
                onPlay={() => setIsPlaying(true)}
                onPause={() => setIsPlaying(false)}
            />
            {/* Play/Pause indicator */}
            {!isPlaying && (
                <div className="absolute inset-0 flex items-center justify-center bg-black/40 pointer-events-none">
                    <div className="w-16 h-16 rounded-full bg-white/20 backdrop-blur-md flex items-center justify-center text-white">
                        <Icon name="play" size={32} className="translate-x-0.5" />
                    </div>
                </div>
            )}
            {/* Mute/Unmute button */}
            <button
                onClick={toggleMute}
                className="absolute top-4 right-4 w-9 h-9 rounded-full bg-black/60 backdrop-blur text-white flex items-center justify-center hover:bg-black/80 transition-colors z-20"
                title={isMuted ? "Unmute" : "Mute"}
            >
                <Icon name={isMuted ? "volume-x" : "volume-2"} size={16} />
            </button>
        </div>
    );
}

// Single Post Card Component
function PostCard({ post, currentUser, onLike, onSave }) {
    const [activeSlide, setActiveSlide] = useState(0);
    const [showComments, setShowComments] = useState(false);
    const [comments, setComments] = useState([]);
    const [newComment, setNewComment] = useState("");
    const [replyTo, setReplyTo] = useState(null);

    const mediaList = post.media || [];
    const currentMedia = mediaList[activeSlide] || {};

    const loadComments = async () => {
        try {
            const res = await fetch(`/api/interactions/comments/${post.post_id}`);
            const data = await res.json();
            if (data.success) setComments(data.comments);
        } catch (e) {
            console.error(e);
        }
    };

    const handleAddComment = async (e) => {
        e.preventDefault();
        if (!newComment.trim()) return;
        try {
            const res = await fetch('/api/interactions/comments/create', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    post_id: post.post_id,
                    parent_comment_id: replyTo ? replyTo.comment_id : null,
                    comment_text: newComment
                })
            });
            const data = await res.json();
            if (data.success) {
                setNewComment("");
                setReplyTo(null);
                loadComments();
                post.comment_count = data.comment_count;
            } else {
                alert(`Trigger validation rejected comment: ${data.error}`);
            }
        } catch (err) {
            console.error(err);
        }
    };

    return (
        <div className="glass-panel rounded-2xl overflow-hidden border border-igBorder shadow-xl">
            {/* Header */}
            <div className="p-3.5 flex items-center justify-between">
                <div className="flex items-center space-x-3">
                    <div className="w-9 h-9 rounded-full bg-gradient-to-tr from-pink-500 to-purple-600 flex items-center justify-center font-bold text-xs uppercase text-white">
                        {post.username ? post.username[0] : 'U'}
                    </div>
                    <div>
                        <div className="flex items-center space-x-1.5">
                            <span className="font-bold text-xs text-white">@{post.username}</span>
                            {post.is_verified && <Icon name="check-circle" size={13} className="text-blue-400" />}
                            {post.post_type === 'reel' && (
                                <span className="text-[10px] bg-purple-500/20 text-purple-300 font-semibold px-1.5 py-0.5 rounded">Reel</span>
                            )}
                        </div>
                        <span className="text-[10px] text-gray-400">{post.created_at}</span>
                    </div>
                </div>
                <button className="text-gray-400 hover:text-white">
                    <Icon name="more-horizontal" size={18} />
                </button>
            </div>

            {/* Media Viewer */}
            <div className="relative bg-black aspect-square flex items-center justify-center overflow-hidden">
                {currentMedia.media_type === 'video' ? (
                    <FeedVideoPlayer src={currentMedia.media_url} />
                ) : (
                    <img src={currentMedia.media_url} onError={handleImgError} className="w-full h-full object-cover" />
                )}

                {/* Carousel Controls */}
                {mediaList.length > 1 && (
                    <>
                        {activeSlide > 0 && (
                            <button
                                onClick={() => setActiveSlide(s => s - 1)}
                                className="absolute left-2 top-1/2 -translate-y-1/2 w-7 h-7 rounded-full bg-black/60 text-white flex items-center justify-center hover:bg-black/80"
                            >
                                <Icon name="chevron-left" size={18} />
                            </button>
                        )}
                        {activeSlide < mediaList.length - 1 && (
                            <button
                                onClick={() => setActiveSlide(s => s + 1)}
                                className="absolute right-2 top-1/2 -translate-y-1/2 w-7 h-7 rounded-full bg-black/60 text-white flex items-center justify-center hover:bg-black/80"
                            >
                                <Icon name="chevron-right" size={18} />
                            </button>
                        )}
                        {/* Slide Indicators */}
                        <div className="absolute bottom-3 left-1/2 -translate-x-1/2 flex space-x-1.5">
                            {mediaList.map((_, i) => (
                                <span
                                    key={i}
                                    className={`w-1.5 h-1.5 rounded-full transition-all ${activeSlide === i ? 'bg-blue-500 w-3' : 'bg-white/50'}`}
                                ></span>
                            ))}
                        </div>
                    </>
                )}

                {/* Audio Tag for Reels */}
                {post.audio && (
                    <div className="absolute top-3 left-3 bg-black/70 backdrop-blur px-2 py-1 rounded-full flex items-center space-x-1.5 text-[11px] text-white">
                        <Icon name="music" size={12} className="text-pink-400" />
                        <span>{post.audio.title} • {post.audio.artist || 'Original'}</span>
                    </div>
                )}
            </div>

            {/* Action Bar */}
            <div className="p-3.5 space-y-2">
                <div className="flex items-center justify-between">
                    <div className="flex items-center space-x-4">
                        <button onClick={onLike} className="transition-transform active:scale-125">
                            <Icon
                                name="heart"
                                size={22}
                                className={post.has_liked ? 'text-pink-500 fill-pink-500 animate-heart' : 'text-gray-300 hover:text-white'}
                            />
                        </button>
                        <button onClick={() => { setShowComments(!showComments); if (!showComments) loadComments(); }} className="text-gray-300 hover:text-white">
                            <Icon name="message-circle" size={22} />
                        </button>
                        <button className="text-gray-300 hover:text-white">
                            <Icon name="send" size={22} />
                        </button>
                    </div>
                    <button onClick={onSave} className="text-gray-300 hover:text-white">
                        <Icon
                            name="bookmark"
                            size={22}
                            className={post.has_saved ? 'text-yellow-400 fill-yellow-400' : ''}
                        />
                    </button>
                </div>

                {/* Likes count */}
                <div className="text-xs font-bold text-white">
                    {post.like_count} {post.like_count === 1 ? 'like' : 'likes'}
                </div>

                {/* Caption & Hashtags */}
                <div className="text-xs text-gray-200">
                    <span className="font-bold mr-1.5 text-white">@{post.username}</span>
                    <span>{post.caption}</span>
                </div>

                {/* Comments Toggle */}
                {post.comment_count > 0 && (
                    <button
                        onClick={() => { setShowComments(!showComments); if (!showComments) loadComments(); }}
                        className="text-[11px] text-gray-400 hover:text-gray-200 block"
                    >
                        {showComments ? 'Hide comments' : `View all ${post.comment_count} comments`}
                    </button>
                )}

                {/* Comments Thread Section */}
                {showComments && (
                    <div className="pt-2 border-t border-gray-800 space-y-3">
                        <div className="max-h-48 overflow-y-auto space-y-2.5 pr-2">
                            {comments.map(c => (
                                <div key={c.comment_id} className={`text-xs ${c.parent_comment_id ? 'ml-6 border-l border-gray-700 pl-2' : ''}`}>
                                    <div className="flex items-baseline space-x-1.5">
                                        <span className="font-bold text-white">@{c.username}</span>
                                        <span className="text-gray-300">{c.comment_text}</span>
                                    </div>
                                    <div className="flex items-center space-x-3 text-[10px] text-gray-500 mt-0.5">
                                        <span>{c.created_at}</span>
                                        <button
                                            onClick={() => setReplyTo(c)}
                                            className="font-semibold text-gray-400 hover:text-blue-400"
                                        >
                                            Reply
                                        </button>
                                    </div>
                                </div>
                            ))}
                        </div>

                        {/* Add Comment Input */}
                        <form onSubmit={handleAddComment} className="flex items-center space-x-2 pt-1">
                            {replyTo && (
                                <div className="text-[10px] bg-blue-900/40 text-blue-300 px-2 py-1 rounded flex items-center space-x-1">
                                    <span>Replying to @{replyTo.username}</span>
                                    <button type="button" onClick={() => setReplyTo(null)}>
                                        <Icon name="x" size={10} />
                                    </button>
                                </div>
                            )}
                            <input
                                type="text"
                                placeholder={replyTo ? "Write a reply..." : "Add a comment..."}
                                value={newComment}
                                onChange={(e) => setNewComment(e.target.value)}
                                className="flex-1 bg-gray-900 border border-gray-700 rounded-lg px-3 py-1.5 text-xs text-white outline-none focus:border-blue-500"
                            />
                            <button
                                type="submit"
                                disabled={!newComment.trim()}
                                className="text-xs font-bold text-blue-400 hover:text-blue-300 disabled:opacity-40"
                            >
                                Post
                            </button>
                        </form>
                    </div>
                )}
            </div>
        </div>
    );
}

// =====================================================================
// 2. REELS VIEW (Immersive Vertical Video Feed)
// =====================================================================
function ReelsView({ currentUser }) {
    const [reels, setReels] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetch('/api/feed/reels')
            .then(r => r.json())
            .then(d => { if (d.success) setReels(d.reels); })
            .finally(() => setLoading(false));
    }, []);

    const handleLikeToggle = async (postId) => {
        try {
            const res = await fetch(`/api/interactions/like/post/${postId}`, { method: 'POST' });
            const data = await res.json();
            if (data.success) {
                setReels(prev => prev.map(r => {
                    if (r.post_id === postId) {
                        return {
                            ...r,
                            has_liked: data.liked,
                            like_count: data.like_count
                        };
                    }
                    return r;
                }));
            }
        } catch (e) {
            console.error(e);
        }
    };

    return (
        <div className="max-w-md mx-auto space-y-6">
            <h2 className="text-lg font-bold flex items-center space-x-2">
                <Icon name="film" size={22} className="text-pink-500" />
                <span>Reels Feed</span>
            </h2>
            {loading ? (
                <div className="text-center py-12 text-gray-400 text-sm">Loading reels...</div>
            ) : reels.length === 0 ? (
                <div className="glass-panel p-8 rounded-2xl text-center text-gray-400">No reels found.</div>
            ) : (
                reels.map(r => (
                    <div key={r.post_id} className="relative aspect-[9/16] rounded-2xl overflow-hidden bg-black shadow-2xl border border-gray-800">
                        <ReelVideoPlayer src={r.media_url} />
                        
                        {/* Overlay info */}
                        <div className="absolute bottom-4 left-4 right-16 space-y-2 pointer-events-none z-10">
                            <div className="flex items-center space-x-2 pointer-events-auto">
                                <span className="font-bold text-sm text-white">@{r.username}</span>
                                {r.is_verified && <Icon name="check-circle" size={14} className="text-blue-400" />}
                            </div>
                            <p className="text-xs text-white drop-shadow">{r.caption}</p>
                            <div className="flex items-center space-x-1.5 text-[11px] text-pink-300 bg-black/50 backdrop-blur px-2.5 py-1 rounded-full w-fit">
                                <Icon name="music" size={12} />
                                <span>{r.audio_title} • {r.audio_artist || 'Original Audio'}</span>
                            </div>
                        </div>

                        {/* Floating Action Bar */}
                        <div className="absolute bottom-4 right-3 flex flex-col items-center space-y-4 z-10">
                            <button
                                onClick={() => handleLikeToggle(r.post_id)}
                                className="flex flex-col items-center text-white space-y-1 group"
                            >
                                <div className="w-10 h-10 rounded-full bg-black/60 flex items-center justify-center hover:bg-black/80 transition-transform group-hover:scale-110">
                                    <Icon name="heart" size={20} className={r.has_liked ? 'text-pink-500 fill-pink-500' : ''} />
                                </div>
                                <span className="text-[10px] font-bold">{r.like_count}</span>
                            </button>
                            <button className="flex flex-col items-center text-white space-y-1">
                                <div className="w-10 h-10 rounded-full bg-black/60 flex items-center justify-center hover:bg-black/80">
                                    <Icon name="message-circle" size={20} />
                                </div>
                                <span className="text-[10px] font-bold">{r.comment_count}</span>
                            </button>
                            <button className="w-10 h-10 rounded-full bg-black/60 flex items-center justify-center text-white hover:bg-black/80">
                                <Icon name="share-2" size={20} />
                            </button>
                        </div>
                    </div>
                ))
            )}
        </div>
    );
}

// =====================================================================
// 3. EXPLORE & SEARCH VIEW
// =====================================================================
function ExploreView({ currentUser }) {
    const [searchQuery, setSearchQuery] = useState("");
    const [searchResults, setSearchResults] = useState([]);
    const [explorePosts, setExplorePosts] = useState([]);
    const [trendingTags, setTrendingTags] = useState([]);

    useEffect(() => {
        fetch('/api/feed/explore')
            .then(r => r.json())
            .then(d => {
                if (d.success) {
                    setExplorePosts(d.posts);
                    setTrendingTags(d.trending_tags || []);
                }
            });
    }, []);

    const handleSearch = async (q) => {
        setSearchQuery(q);
        if (!q.trim()) {
            setSearchResults([]);
            return;
        }
        try {
            const res = await fetch(`/api/users/search?q=${encodeURIComponent(q)}`);
            const data = await res.json();
            if (data.success) setSearchResults(data.users);
        } catch (e) {
            console.error(e);
        }
    };

    return (
        <div className="space-y-6">
            {/* Search Bar */}
            <div className="max-w-md mx-auto relative">
                <input
                    type="text"
                    placeholder="Search users or accounts..."
                    value={searchQuery}
                    onChange={(e) => handleSearch(e.target.value)}
                    className="w-full bg-gray-900 border border-gray-700 rounded-xl px-10 py-3 text-sm text-white placeholder-gray-500 outline-none focus:border-blue-500 transition-all shadow-inner"
                />
                <Icon name="search" size={18} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-gray-500" />
            </div>

            {/* Search Results Dropdown */}
            {searchResults.length > 0 && (
                <div className="max-w-md mx-auto glass-panel p-2 rounded-xl space-y-1">
                    {searchResults.map(u => (
                        <div key={u.user_id} className="flex items-center justify-between p-2 hover:bg-gray-800 rounded-lg cursor-pointer">
                            <div className="flex items-center space-x-2.5">
                                <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-blue-500 to-indigo-600 flex items-center justify-center font-bold text-xs uppercase text-white">
                                    {u.username[0]}
                                </div>
                                <div>
                                    <div className="text-xs font-bold text-white flex items-center space-x-1">
                                        <span>@{u.username}</span>
                                        {u.is_verified && <Icon name="check-circle" size={12} className="text-blue-400" />}
                                    </div>
                                    <span className="text-[10px] text-gray-400">{u.full_name}</span>
                                </div>
                            </div>
                            <span className="text-[10px] text-gray-500">{u.follower_count} followers</span>
                        </div>
                    ))}
                </div>
            )}

            {/* Trending Hashtags */}
            {trendingTags.length > 0 && (
                <div className="flex items-center space-x-2 overflow-x-auto pb-2">
                    <span className="text-xs font-bold text-gray-400 flex items-center space-x-1">
                        <Icon name="hash" size={14} className="text-pink-500" />
                        <span>Trending:</span>
                    </span>
                    {trendingTags.map(t => (
                        <span key={t.tag_name} className="text-xs bg-gray-900 border border-gray-800 hover:border-pink-500/50 px-3 py-1.5 rounded-full text-pink-300 font-medium cursor-pointer transition-colors">
                            #{t.tag_name} <span className="text-[10px] text-gray-500">({t.post_count})</span>
                        </span>
                    ))}
                </div>
            )}

            {/* Explore Posts Grid */}
            <div className="grid grid-cols-3 gap-4">
                {explorePosts.map(p => (
                    <div key={p.post_id} className="group relative aspect-square rounded-xl overflow-hidden bg-gray-900 cursor-pointer shadow-md">
                        {p.media_url && p.media_url.endsWith('.mp4') ? (
                            <video src={p.media_url} muted loop autoPlay playsInline className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300 pointer-events-none" />
                        ) : (
                            <img src={p.media_url} onError={handleImgError} className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300" />
                        )}
                        {p.media_url && p.media_url.endsWith('.mp4') && (
                            <div className="absolute top-2 right-2 z-10 text-white drop-shadow">
                                <Icon name="film" size={16} />
                            </div>
                        )}
                        <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center space-x-6 text-white text-sm font-bold">
                            <span className="flex items-center space-x-1.5">
                                <Icon name="heart" size={18} className="text-pink-500 fill-pink-500" />
                                <span>{p.like_count}</span>
                            </span>
                            <span className="flex items-center space-x-1.5">
                                <Icon name="message-circle" size={18} className="text-white fill-white" />
                                <span>{p.comment_count}</span>
                            </span>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    );
}

// =====================================================================
// 4. MESSAGES / DIRECT CHAT VIEW
// =====================================================================
function MessagesView({ currentUser, allUsers }) {
    const [conversations, setConversations] = useState([]);
    const [activeConvId, setActiveConvId] = useState(null);
    const [messages, setMessages] = useState([]);
    const [newMsg, setNewMsg] = useState("");
    const [newChatModalOpen, setNewChatModalOpen] = useState(false);

    const loadConversations = async () => {
        try {
            const res = await fetch('/api/chat/conversations');
            const data = await res.json();
            if (data.success) {
                setConversations(data.conversations);
                if (data.conversations.length > 0 && !activeConvId) {
                    setActiveConvId(data.conversations[0].conversation_id);
                }
            }
        } catch (e) {
            console.error(e);
        }
    };

    const loadMessages = async (cid) => {
        try {
            const res = await fetch(`/api/chat/messages/${cid}`);
            const data = await res.json();
            if (data.success) setMessages(data.messages);
        } catch (e) {
            console.error(e);
        }
    };

    useEffect(() => {
        loadConversations();
    }, [currentUser]);

    useEffect(() => {
        if (activeConvId) loadMessages(activeConvId);
    }, [activeConvId]);

    const handleSendMessage = async (e) => {
        e.preventDefault();
        if (!newMsg.trim() || !activeConvId) return;
        try {
            const res = await fetch('/api/chat/send', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    conversation_id: activeConvId,
                    message_text: newMsg
                })
            });
            const data = await res.json();
            if (data.success) {
                setNewMsg("");
                loadMessages(activeConvId);
                loadConversations();
            } else {
                alert(`Message blocked by trigger: ${data.error}`);
            }
        } catch (err) {
            console.error(err);
        }
    };

    const activeConv = conversations.find(c => c.conversation_id === activeConvId);

    return (
        <div className="glass-panel rounded-2xl h-[calc(100vh-6rem)] flex overflow-hidden border border-igBorder">
            {/* Conversations List */}
            <div className="w-80 border-r border-igBorder flex flex-col">
                <div className="p-4 border-b border-igBorder flex items-center justify-between">
                    <span className="font-bold text-sm text-white">Direct Messages</span>
                    <button
                        onClick={() => setNewChatModalOpen(true)}
                        className="text-gray-400 hover:text-white p-1 rounded-lg hover:bg-gray-800"
                    >
                        <Icon name="edit" size={18} />
                    </button>
                </div>
                <div className="flex-1 overflow-y-auto p-2 space-y-1">
                    {conversations.map(c => {
                        const otherParts = (c.participants || []).filter(p => p.user_id !== currentUser?.user_id);
                        const chatTitle = c.is_group 
                            ? `Group (${otherParts.map(p => p.username).join(', ')})`
                            : `@${otherParts[0]?.username || 'chat'}`;
                        const isSelected = c.conversation_id === activeConvId;

                        return (
                            <div
                                key={c.conversation_id}
                                onClick={() => setActiveConvId(c.conversation_id)}
                                className={`p-3 rounded-xl cursor-pointer flex items-center space-x-3 transition-colors ${
                                    isSelected ? 'bg-gray-800' : 'hover:bg-gray-900/60'
                                }`}
                            >
                                <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-purple-600 to-blue-500 flex items-center justify-center font-bold text-xs uppercase flex-shrink-0 text-white">
                                    {c.is_group ? <Icon name="users" size={16} /> : (otherParts[0]?.username?.[0] || 'U')}
                                </div>
                                <div className="min-w-0 flex-1">
                                    <div className="text-xs font-bold text-white truncate">{chatTitle}</div>
                                    <div className="text-[11px] text-gray-400 truncate">{c.last_message}</div>
                                </div>
                            </div>
                        );
                    })}
                </div>
            </div>

            {/* Chat Room */}
            <div className="flex-1 flex flex-col bg-gray-950/40">
                {activeConv ? (
                    <>
                        {/* Header */}
                        <div className="p-3.5 border-b border-igBorder flex items-center space-x-3 bg-gray-900/60">
                            <span className="font-bold text-xs text-white">
                                {activeConv.is_group ? 'Group Chat' : `@${activeConv.participants?.find(p => p.user_id !== currentUser?.user_id)?.username}`}
                            </span>
                            <span className="text-[10px] text-gray-500">ID #{activeConv.conversation_id}</span>
                        </div>

                        {/* Message list */}
                        <div className="flex-1 p-4 overflow-y-auto space-y-3">
                            {messages.map(m => {
                                const isMe = m.sender_id === currentUser?.user_id;
                                return (
                                    <div key={m.message_id} className={`flex flex-col ${isMe ? 'items-end' : 'items-start'}`}>
                                        <span className="text-[10px] text-gray-500 mb-1 font-mono">@{m.sender_username}</span>
                                        <div className={`max-w-xs md:max-w-md px-4 py-2.5 rounded-2xl text-xs ${
                                            isMe ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white' : 'bg-gray-800 text-gray-200'
                                        }`}>
                                            {m.message_text}
                                        </div>
                                        <span className="text-[9px] text-gray-500 mt-1">{m.sent_at}</span>
                                    </div>
                                );
                            })}
                        </div>

                        {/* Input Box */}
                        <form onSubmit={handleSendMessage} className="p-3 border-t border-igBorder flex items-center space-x-2 bg-gray-900/40">
                            <input
                                type="text"
                                placeholder="Message..."
                                value={newMsg}
                                onChange={(e) => setNewMsg(e.target.value)}
                                className="flex-1 bg-gray-900 border border-gray-700 rounded-xl px-4 py-2.5 text-xs text-white outline-none focus:border-blue-500"
                            />
                            <button
                                type="submit"
                                disabled={!newMsg.trim()}
                                className="bg-blue-600 hover:bg-blue-500 disabled:opacity-40 text-white p-2.5 rounded-xl transition-colors"
                            >
                                <Icon name="send" size={16} />
                            </button>
                        </form>
                    </>
                ) : (
                    <div className="flex-1 flex items-center justify-center text-gray-500 text-sm">
                        Select a conversation to start chatting
                    </div>
                )}
            </div>

            {/* New Chat Modal */}
            {newChatModalOpen && (
                <NewChatModal
                    allUsers={allUsers.filter(u => u.user_id !== currentUser?.user_id)}
                    onClose={() => setNewChatModalOpen(false)}
                    onCreated={(cid) => {
                        setNewChatModalOpen(false);
                        loadConversations();
                        setActiveConvId(cid);
                    }}
                />
            )}
        </div>
    );
}

// =====================================================================
// 5. NOTIFICATIONS VIEW
// =====================================================================
function NotificationsView({ currentUser }) {
    const [notifications, setNotifications] = useState([]);

    const loadNotifs = async () => {
        try {
            const res = await fetch('/api/interactions/notifications');
            const data = await res.json();
            if (data.success) setNotifications(data.notifications);
        } catch (e) {
            console.error(e);
        }
    };

    useEffect(() => {
        loadNotifs();
    }, [currentUser]);

    const markRead = async (nid) => {
        try {
            await fetch(`/api/interactions/notifications/read/${nid}`, { method: 'POST' });
            setNotifications(prev => prev.map(n => n.notification_id === nid ? { ...n, is_read: true } : n));
        } catch (e) {
            console.error(e);
        }
    };

    return (
        <div className="max-w-xl mx-auto space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-igBorder">
                <h2 className="text-lg font-bold flex items-center space-x-2">
                    <Icon name="bell" size={20} className="text-pink-500" />
                    <span>Notifications</span>
                </h2>
                <span className="text-xs text-gray-400">Trigger Generated Feed</span>
            </div>

            {notifications.length === 0 ? (
                <div className="glass-panel p-8 rounded-2xl text-center text-gray-400">No notifications yet.</div>
            ) : (
                notifications.map(n => (
                    <div
                        key={n.notification_id}
                        onClick={() => markRead(n.notification_id)}
                        className={`p-3.5 rounded-xl border flex items-center justify-between cursor-pointer transition-colors ${
                            n.is_read ? 'bg-gray-900/50 border-gray-800 text-gray-400' : 'bg-gray-800/90 border-blue-500/30 text-white shadow-md'
                        }`}
                    >
                        <div className="flex items-center space-x-3">
                            <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-pink-500 to-amber-500 flex items-center justify-center font-bold text-xs uppercase text-white">
                                {n.actor_username ? n.actor_username[0] : 'N'}
                            </div>
                            <div className="text-xs">
                                <span className="font-bold mr-1 text-white">@{n.actor_username}</span>
                                <span>
                                    {n.type === 'like' && 'liked your post or comment.'}
                                    {n.type === 'comment' && 'commented on your post.'}
                                    {n.type === 'follow' && 'started following you.'}
                                    {n.type === 'mention' && 'mentioned you in a post.'}
                                </span>
                                <div className="text-[10px] text-gray-500 mt-0.5">{n.created_at}</div>
                            </div>
                        </div>
                        {!n.is_read && <span className="w-2 h-2 rounded-full bg-blue-500"></span>}
                    </div>
                ))
            )}
        </div>
    );
}

// =====================================================================
// 6. PROFILE VIEW (Stats, Bio Editor, Posts Grid, Saved Posts)
// =====================================================================
function ProfileView({ currentUser, onUserUpdated }) {
    const [profile, setProfile] = useState(null);
    const [posts, setPosts] = useState([]);
    const [savedPosts, setSavedPosts] = useState([]);
    const [activeTab, setActiveTab] = useState('posts'); // posts, saved
    const [editBioOpen, setEditBioOpen] = useState(false);

    const loadProfile = async () => {
        if (!currentUser) return;
        try {
            const res = await fetch(`/api/users/${currentUser.user_id}`);
            const data = await res.json();
            if (data.success) {
                setProfile(data.user);
                setPosts(data.posts || []);
            }
            const sRes = await fetch('/api/users/saved');
            const sData = await sRes.json();
            if (sData.success) setSavedPosts(sData.saved_posts || []);
        } catch (e) {
            console.error(e);
        }
    };

    useEffect(() => {
        loadProfile();
    }, [currentUser]);

    if (!profile) return <div className="text-center py-12 text-gray-400">Loading profile...</div>;

    return (
        <div className="max-w-3xl mx-auto space-y-8">
            {/* Header info */}
            <div className="flex items-start space-x-8">
                <div className="w-24 h-24 rounded-full bg-gradient-to-tr from-pink-500 via-rose-500 to-amber-500 p-1 flex-shrink-0 shadow-xl">
                    <div className="w-full h-full rounded-full bg-igDark flex items-center justify-center font-extrabold text-3xl uppercase text-white">
                        {profile.username[0]}
                    </div>
                </div>

                <div className="space-y-4 flex-1">
                    <div className="flex items-center space-x-4">
                        <h2 className="text-xl font-bold text-white flex items-center space-x-1.5">
                            <span>@{profile.username}</span>
                            {profile.is_verified && <Icon name="check-circle" size={18} className="text-blue-400" />}
                        </h2>
                        <button
                            onClick={() => setEditBioOpen(true)}
                            className="bg-gray-800 hover:bg-gray-700 text-xs font-semibold px-3.5 py-1.5 rounded-lg text-white border border-gray-700"
                        >
                            Edit Profile
                        </button>
                    </div>

                    {/* Stats */}
                    <div className="flex items-center space-x-8 text-sm">
                        <span><b className="text-white">{profile.post_count}</b> posts</span>
                        <span><b className="text-white">{profile.follower_count}</b> followers</span>
                        <span><b className="text-white">{profile.following_count}</b> following</span>
                    </div>

                    {/* Bio */}
                    <div>
                        <div className="font-bold text-sm text-white">{profile.full_name}</div>
                        <p className="text-xs text-gray-300 mt-1 whitespace-pre-wrap">{profile.bio || 'No bio yet.'}</p>
                    </div>
                </div>
            </div>

            {/* Tabs */}
            <div className="border-t border-igBorder flex justify-center space-x-12">
                <button
                    onClick={() => setActiveTab('posts')}
                    className={`py-3 flex items-center space-x-2 text-xs font-bold border-t-2 -mt-[1px] transition-colors ${
                        activeTab === 'posts' ? 'border-white text-white' : 'border-transparent text-gray-500 hover:text-gray-300'
                    }`}
                >
                    <Icon name="grid" size={16} />
                    <span>POSTS</span>
                </button>
                <button
                    onClick={() => setActiveTab('saved')}
                    className={`py-3 flex items-center space-x-2 text-xs font-bold border-t-2 -mt-[1px] transition-colors ${
                        activeTab === 'saved' ? 'border-white text-white' : 'border-transparent text-gray-500 hover:text-gray-300'
                    }`}
                >
                    <Icon name="bookmark" size={16} />
                    <span>SAVED</span>
                </button>
            </div>

            {/* Grid */}
            {activeTab === 'posts' && (
                <div className="grid grid-cols-3 gap-4">
                    {posts.length === 0 ? (
                        <div className="col-span-3 text-center py-12 text-gray-500 text-xs">No posts yet.</div>
                    ) : (
                        posts.map(p => (
                            <div key={p.post_id} className="aspect-square bg-gray-900 rounded-xl overflow-hidden relative group">
                                {p.media_url && p.media_url.endsWith('.mp4') ? (
                                    <video src={p.media_url} muted loop autoPlay playsInline className="w-full h-full object-cover pointer-events-none" />
                                ) : (
                                    <img src={p.media_url} onError={handleImgError} className="w-full h-full object-cover" />
                                )}
                                {p.media_url && p.media_url.endsWith('.mp4') && (
                                    <div className="absolute top-2 right-2 z-10 text-white drop-shadow">
                                        <Icon name="film" size={14} />
                                    </div>
                                )}
                                <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 flex items-center justify-center space-x-4 text-white text-xs font-bold transition-opacity">
                                    <span>❤️ {p.like_count}</span>
                                    <span>💬 {p.comment_count}</span>
                                </div>
                            </div>
                        ))
                    )}
                </div>
            )}

            {activeTab === 'saved' && (
                <div className="grid grid-cols-3 gap-4">
                    {savedPosts.length === 0 ? (
                        <div className="col-span-3 text-center py-12 text-gray-500 text-xs">No saved bookmarks.</div>
                    ) : (
                        savedPosts.map(p => (
                            <div key={p.post_id} className="aspect-square bg-gray-900 rounded-xl overflow-hidden relative group">
                                {p.media_url && p.media_url.endsWith('.mp4') ? (
                                    <video src={p.media_url} muted loop autoPlay playsInline className="w-full h-full object-cover pointer-events-none" />
                                ) : (
                                    <img src={p.media_url} onError={handleImgError} className="w-full h-full object-cover" />
                                )}
                                {p.media_url && p.media_url.endsWith('.mp4') && (
                                    <div className="absolute top-2 right-2 z-10 text-white drop-shadow">
                                        <Icon name="film" size={14} />
                                    </div>
                                )}
                                <div className="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 flex items-center justify-center space-x-4 text-white text-xs font-bold transition-opacity">
                                    <span>❤️ {p.like_count}</span>
                                    <span>💬 {p.comment_count}</span>
                                </div>
                            </div>
                        ))
                    )}
                </div>
            )}

            {/* Edit Bio Modal */}
            {editBioOpen && (
                <EditBioModal
                    currentBio={profile.bio || ''}
                    onClose={() => setEditBioOpen(false)}
                    onUpdated={() => {
                        setEditBioOpen(false);
                        loadProfile();
                        onUserUpdated();
                    }}
                />
            )}
        </div>
    );
}

// =====================================================================
// 7. ER SCHEMA & DATABASE ARCHITECTURE VISUALIZER (20 TABLES)
// =====================================================================
function SchemaVisualizerView() {
    const [schema, setSchema] = useState({ tables: [], relationships: [] });
    const [selectedGroup, setSelectedGroup] = useState('ALL');

    useEffect(() => {
        fetch('/api/system/schema-diagram')
            .then(r => r.json())
            .then(d => { if (d.success) setSchema(d); });
    }, []);

    const groups = ['ALL', 'Identity', 'Social Graph', 'Content', 'Engagement', 'Messaging', 'Discovery', 'Notifications'];

    const filteredTables = selectedGroup === 'ALL' 
        ? schema.tables 
        : schema.tables.filter(t => t.group === selectedGroup);

    return (
        <div className="space-y-6">
            <div className="flex items-center justify-between pb-4 border-b border-igBorder">
                <div>
                    <h2 className="text-xl font-extrabold text-white flex items-center space-x-2">
                        <Icon name="database" size={24} className="text-blue-500" />
                        <span>Interactive Database Schema (20 InnoDB Tables)</span>
                    </h2>
                    <p className="text-xs text-gray-400 mt-1">
                        Normalized relational schema with composite foreign keys, exclusive arcs, and trigger counters.
                    </p>
                </div>
                <div className="flex space-x-1.5 overflow-x-auto">
                    {groups.map(g => (
                        <button
                            key={g}
                            onClick={() => setSelectedGroup(g)}
                            className={`px-3 py-1 rounded-lg text-xs font-semibold transition-all ${
                                selectedGroup === g
                                    ? 'bg-blue-600 text-white shadow-md'
                                    : 'bg-gray-800 text-gray-400 hover:bg-gray-700'
                            }`}
                        >
                            {g}
                        </button>
                    ))}
                </div>
            </div>

            {/* Table Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {filteredTables.map(t => (
                    <div key={t.name} className="glass-panel rounded-xl overflow-hidden border border-igBorder shadow-md">
                        <div className="p-3 bg-gray-900 border-b border-gray-800 flex items-center justify-between">
                            <span className="font-mono font-bold text-sm text-pink-400">{t.name}</span>
                            <span className="text-[10px] font-semibold bg-gray-800 text-gray-300 px-2 py-0.5 rounded">
                                {t.group}
                            </span>
                        </div>
                        <div className="p-3 space-y-1.5 font-mono text-[11px]">
                            <div className="text-yellow-400 font-semibold mb-1 flex items-center space-x-1">
                                <Icon name="key" size={12} />
                                <span>PK: {t.pk}</span>
                            </div>
                            <div className="space-y-1 text-gray-300 pl-2 max-h-36 overflow-y-auto">
                                {t.cols.map(c => (
                                    <div key={c} className={c.includes('FK') ? 'text-blue-300' : ''}>
                                        {c}
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                ))}
            </div>

            {/* Relationships & Integrity Guarantees */}
            <div className="glass-panel p-5 rounded-2xl border border-igBorder space-y-3">
                <h3 className="font-bold text-sm text-white flex items-center space-x-2">
                    <Icon name="git-merge" size={18} className="text-emerald-400" />
                    <span>Relational Constraints & Viva Talking Points</span>
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs text-gray-300">
                    <div className="bg-gray-900/60 p-3 rounded-xl border border-gray-800">
                        <b className="text-white block mb-1">Composite Foreign Key (Threaded Comments):</b>
                        Comment references <code className="text-blue-400">(parent_comment_id, post_id)</code> so replies can never reference a comment on another post.
                    </div>
                    <div className="bg-gray-900/60 p-3 rounded-xl border border-gray-800">
                        <b className="text-white block mb-1">Exclusive Arc Integrity (Likes):</b>
                        Enforced by <code className="text-pink-400">trg_likes_bi</code>: a like references either a post or a comment, never both, never neither.
                    </div>
                    <div className="bg-gray-900/60 p-3 rounded-xl border border-gray-800">
                        <b className="text-white block mb-1">Cascade Invalidation Counter Protection:</b>
                        In MySQL 8.0, <code className="text-yellow-400">ON DELETE CASCADE</code> does not fire triggers. Hence <code className="text-emerald-400">sp_delete_user()</code> handles atomic cleanup.
                    </div>
                    <div className="bg-gray-900/60 p-3 rounded-xl border border-gray-800">
                        <b className="text-white block mb-1">Deterministic Triggers vs CHECK:</b>
                        MySQL 8 forbids non-deterministic functions (<code className="text-purple-400">CURDATE(), NOW()</code>) in CHECK constraints; triggers enforce age & expiration.
                    </div>
                </div>
            </div>
        </div>
    );
}

// =====================================================================
// 8. SQL & TRANSACTIONS VIVA LAB (STAR FEATURE)
// Segregated pure SQL execution with before/inside/after tabular outputs!
// =====================================================================
function VivaLabView() {
    const [subTab, setSubTab] = useState('transactions'); // transactions, triggers, raw_sql
    const [transactions, setTransactions] = useState([]);
    const [triggers, setTriggers] = useState([]);
    const [activeTxId, setActiveTxId] = useState('tx1');
    const [activeTrigId, setActiveTrigId] = useState('tr1');
    const [txResult, setTxResult] = useState(null);
    const [trigResult, setTrigResult] = useState(null);
    const [executing, setExecuting] = useState(false);
    const [rawSqlFile, setRawSqlFile] = useState('transactions.sql');
    const [rawSqlContent, setRawSqlContent] = useState('');

    useEffect(() => {
        fetch('/api/lab/transactions')
            .then(r => r.json())
            .then(d => { if (d.success) setTransactions(d.transactions); });

        fetch('/api/lab/triggers')
            .then(r => r.json())
            .then(d => { if (d.success) setTriggers(d.triggers); });
    }, []);

    useEffect(() => {
        if (subTab === 'raw_sql') {
            loadRawSql(rawSqlFile);
        }
    }, [subTab, rawSqlFile]);

    const loadRawSql = async (filename) => {
        try {
            const res = await fetch(`/api/lab/sql-files/${filename}`);
            const data = await res.json();
            if (data.success) setRawSqlContent(data.content);
        } catch (e) {
            console.error(e);
        }
    };

    const runTransaction = async (txId) => {
        setExecuting(true);
        setTxResult(null);
        try {
            const res = await fetch(`/api/lab/transactions/run/${txId}`, { method: 'POST' });
            const data = await res.json();
            setTxResult(data);
        } catch (e) {
            console.error(e);
        } finally {
            setExecuting(false);
        }
    };

    const testTrigger = async (trigId) => {
        setExecuting(true);
        setTrigResult(null);
        try {
            const res = await fetch(`/api/lab/triggers/test/${trigId}`, { method: 'POST' });
            const data = await res.json();
            setTrigResult(data);
        } catch (e) {
            console.error(e);
        } finally {
            setExecuting(false);
        }
    };

    const selectedTx = transactions.find(t => t.id === activeTxId) || transactions[0];
    const selectedTrig = triggers.find(t => t.id === activeTrigId) || triggers[0];

    return (
        <div className="space-y-6">
            {/* Header & Sub-Tabs */}
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-igBorder">
                <div>
                    <h2 className="text-xl font-extrabold text-white flex items-center space-x-2">
                        <Icon name="cpu" size={24} className="text-purple-400" />
                        <span>SQL & Transactions Viva Lab (CS257 Tutorial)</span>
                    </h2>
                    <p className="text-xs text-gray-400 mt-1">
                        Strictly segregated SQL execution. Test ACID transactions, savepoints, 2PL, MVCC, and triggers live.
                    </p>
                </div>
                <div className="flex bg-gray-900 p-1 rounded-xl border border-gray-800">
                    {[
                        { id: 'transactions', label: '1. Transactions Lab', icon: 'zap' },
                        { id: 'triggers', label: '2. Triggers Lab', icon: 'shield-alert' },
                        { id: 'raw_sql', label: '3. Pure SQL File Viewer', icon: 'file-text' }
                    ].map(st => (
                        <button
                            key={st.id}
                            onClick={() => setSubTab(st.id)}
                            className={`flex items-center space-x-2 px-3.5 py-2 rounded-lg text-xs font-bold transition-all ${
                                subTab === st.id ? 'bg-gradient-to-r from-purple-600 to-pink-600 text-white shadow-md' : 'text-gray-400 hover:text-white'
                            }`}
                        >
                            <Icon name={st.icon} size={15} />
                            <span>{st.label}</span>
                        </button>
                    ))}
                </div>
            </div>

            {/* TAB 1: TRANSACTIONS LAB */}
            {subTab === 'transactions' && selectedTx && (
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                    {/* Left: Transaction Selectors */}
                    <div className="lg:col-span-4 space-y-2 max-h-[75vh] overflow-y-auto pr-1">
                        <div className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2">
                            All 12 Transaction Scenarios ({transactions.length} Active)
                        </div>
                        {transactions.map(t => (
                            <div
                                key={t.id}
                                onClick={() => { setActiveTxId(t.id); setTxResult(null); }}
                                className={`p-3 rounded-xl cursor-pointer border transition-all ${
                                    activeTxId === t.id
                                        ? 'bg-purple-950/40 border-purple-500/60 text-white shadow-lg shadow-purple-900/20'
                                        : 'bg-gray-900/40 border-gray-800 text-gray-300 hover:bg-gray-800/60'
                                }`}
                            >
                                <div className="flex items-center justify-between mb-1">
                                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-gray-800 text-purple-300 font-semibold">
                                        {t.category}
                                    </span>
                                </div>
                                <div className="text-xs font-bold truncate">{t.title}</div>
                                <div className="text-[11px] text-gray-400 mt-1 line-clamp-2">{t.summary}</div>
                            </div>
                        ))}
                    </div>

                    {/* Right: Code Viewer & Interactive Runner */}
                    <div className="lg:col-span-8 space-y-5">
                        <div className="glass-panel p-5 rounded-2xl border border-igBorder space-y-4">
                            <div className="flex items-start justify-between">
                                <div>
                                    <span className="text-xs font-mono text-purple-400 font-semibold uppercase">{selectedTx.category}</span>
                                    <h3 className="text-base font-bold text-white mt-0.5">{selectedTx.title}</h3>
                                </div>
                                <button
                                    onClick={() => runTransaction(selectedTx.id)}
                                    disabled={executing}
                                    className="flex items-center space-x-2 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500 disabled:opacity-50 text-white font-bold text-xs px-4 py-2.5 rounded-xl shadow-lg shadow-pink-600/20 transition-all flex-shrink-0"
                                >
                                    <Icon name={executing ? "loader" : "play"} size={16} className={executing ? "animate-spin" : ""} />
                                    <span>{executing ? "Running..." : "Run Transaction Live"}</span>
                                </button>
                            </div>

                            {/* Raw SQL Box */}
                            <div className="space-y-1.5">
                                <div className="text-[11px] font-bold text-gray-400 flex items-center justify-between">
                                    <span>Segregated SQL Code (from sql/transactions.sql):</span>
                                    <span className="text-[10px] text-gray-500">Pure MySQL 8.0</span>
                                </div>
                                <pre className="bg-gray-950 p-4 rounded-xl text-xs font-mono text-emerald-400 overflow-x-auto border border-gray-800 leading-relaxed shadow-inner">
                                    {selectedTx.sql}
                                </pre>
                            </div>

                            {/* Theoretical Explanation */}
                            <div className="bg-gray-900/80 p-3.5 rounded-xl border border-gray-800 text-xs text-gray-300">
                                <b className="text-amber-300 flex items-center space-x-1 mb-1">
                                    <Icon name="info" size={14} />
                                    <span>Viva Talking Points / Theoretical Explanation:</span>
                                </b>
                                <p className="leading-relaxed">{selectedTx.explanation}</p>
                            </div>
                        </div>

                        {/* Execution Output Tables */}
                        {txResult && (
                            <div className="glass-panel p-5 rounded-2xl border border-igBorder space-y-4 animate-fade-in">
                                <div className="flex items-center justify-between border-b border-gray-800 pb-2">
                                    <h4 className="text-sm font-bold text-white flex items-center space-x-2">
                                        <Icon name="check-circle" size={18} className="text-emerald-400" />
                                        <span>Execution Stages & Tabular Verification</span>
                                    </h4>
                                    <span className="text-[11px] font-mono text-emerald-400 font-bold bg-emerald-950/40 px-2 py-0.5 rounded">
                                        {txResult.verdict}
                                    </span>
                                </div>

                                <div className="space-y-4">
                                    {txResult.stages?.map((stage, idx) => (
                                        <div key={idx} className="space-y-1.5">
                                            <div className="text-xs font-bold text-gray-300">{stage.label}</div>
                                            <div className="overflow-x-auto bg-gray-950 rounded-lg border border-gray-800">
                                                <table className="w-full text-left text-xs font-mono">
                                                    <thead className="bg-gray-900 text-gray-400 border-b border-gray-800">
                                                        <tr>
                                                            {stage.data?.[0] && Object.keys(stage.data[0]).map(col => (
                                                                <th key={col} className="p-2 font-semibold text-gray-300">{col}</th>
                                                            ))}
                                                        </tr>
                                                    </thead>
                                                    <tbody className="divide-y divide-gray-800">
                                                        {stage.data?.map((row, rIdx) => (
                                                            <tr key={rIdx} className="hover:bg-gray-900/40">
                                                                {Object.values(row).map((val, cIdx) => (
                                                                    <td key={cIdx} className="p-2 text-gray-200">{String(val)}</td>
                                                                ))}
                                                            </tr>
                                                        ))}
                                                    </tbody>
                                                </table>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* TAB 2: TRIGGERS LAB */}
            {subTab === 'triggers' && selectedTrig && (
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
                    {/* Left: Trigger Selector */}
                    <div className="lg:col-span-4 space-y-2 max-h-[75vh] overflow-y-auto pr-1">
                        <div className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-2">
                            All 25 Triggers in Database ({triggers.length} Active)
                        </div>
                        {triggers.map(tr => (
                            <div
                                key={tr.id}
                                onClick={() => { setActiveTrigId(tr.id); setTrigResult(null); }}
                                className={`p-3 rounded-xl cursor-pointer border transition-all ${
                                    activeTrigId === tr.id
                                        ? 'bg-pink-950/40 border-pink-500/60 text-white shadow-lg shadow-pink-900/20'
                                        : 'bg-gray-900/40 border-gray-800 text-gray-300 hover:bg-gray-800/60'
                                }`}
                            >
                                <div className="flex items-center justify-between mb-1">
                                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-gray-800 text-pink-300 font-semibold">
                                        {tr.timing} on {tr.table}
                                    </span>
                                </div>
                                <div className="text-xs font-bold truncate">{tr.title}</div>
                                <div className="text-[11px] text-gray-400 mt-0.5 font-mono truncate">{tr.name}</div>
                            </div>
                        ))}
                    </div>

                    {/* Right: Trigger Details & Error Simulation */}
                    <div className="lg:col-span-8 space-y-5">
                        <div className="glass-panel p-5 rounded-2xl border border-igBorder space-y-4">
                            <div className="flex items-start justify-between">
                                <div>
                                    <span className="text-xs font-mono text-pink-400 font-semibold">{selectedTrig.name} • {selectedTrig.category}</span>
                                    <h3 className="text-base font-bold text-white mt-0.5">{selectedTrig.title}</h3>
                                </div>
                                <button
                                    onClick={() => testTrigger(selectedTrig.id)}
                                    disabled={executing}
                                    className="flex items-center space-x-2 bg-gradient-to-r from-pink-600 to-rose-600 hover:from-pink-500 hover:to-rose-500 disabled:opacity-50 text-white font-bold text-xs px-4 py-2.5 rounded-xl shadow-lg shadow-pink-600/20 transition-all flex-shrink-0"
                                >
                                    <Icon name={executing ? "loader" : "shield-alert"} size={16} className={executing ? "animate-spin" : ""} />
                                    <span>{executing ? "Testing..." : "Test Trigger (Violate Rule)"}</span>
                                </button>
                            </div>

                            {/* ECA Breakdown Table */}
                            <div className="grid grid-cols-3 gap-2 bg-gray-900 p-3 rounded-xl border border-gray-800 text-xs">
                                <div>
                                    <span className="text-gray-400 text-[10px] uppercase font-bold block">ECA: Event</span>
                                    <span className="font-mono text-white text-[11px]">{selectedTrig.event}</span>
                                </div>
                                <div>
                                    <span className="text-gray-400 text-[10px] uppercase font-bold block">ECA: Condition</span>
                                    <span className="font-mono text-amber-300 text-[11px]">{selectedTrig.condition}</span>
                                </div>
                                <div>
                                    <span className="text-gray-400 text-[10px] uppercase font-bold block">ECA: Action</span>
                                    <span className="font-mono text-pink-300 text-[11px]">{selectedTrig.action}</span>
                                </div>
                            </div>

                            {/* Trigger SQL */}
                            <div className="space-y-1.5">
                                <span className="text-[11px] font-bold text-gray-400">Trigger Definition:</span>
                                <pre className="bg-gray-950 p-4 rounded-xl text-xs font-mono text-pink-300 overflow-x-auto border border-gray-800 leading-relaxed shadow-inner">
                                    {selectedTrig.sql}
                                </pre>
                            </div>
                        </div>

                        {/* Test Execution Output */}
                        {trigResult && (
                            <div className="glass-panel p-5 rounded-2xl border border-igBorder space-y-3 animate-fade-in">
                                <div className="flex items-center justify-between border-b border-gray-800 pb-2">
                                    <h4 className="text-sm font-bold text-white flex items-center space-x-2">
                                        <Icon name="alert-triangle" size={18} className="text-amber-400" />
                                        <span>Trigger Interception Outcome</span>
                                    </h4>
                                    <span className="text-[11px] font-mono text-pink-400 font-bold bg-pink-950/40 px-2 py-0.5 rounded">
                                        {trigResult.result_status}
                                    </span>
                                </div>

                                <div className="bg-gray-950 p-3.5 rounded-xl border border-red-900/40 space-y-2">
                                    <div className="text-[10px] text-gray-500 uppercase font-mono">Executed Test Mutation:</div>
                                    <code className="text-xs text-gray-300 font-mono block bg-gray-900 p-2 rounded">
                                        {trigResult.sql_executed}
                                    </code>
                                    <div className="text-[10px] text-gray-500 uppercase font-mono mt-2">MySQL Signal Raised:</div>
                                    <div className="text-xs font-mono text-red-400 font-bold">
                                        {trigResult.error_raised}
                                    </div>
                                </div>

                                <p className="text-xs text-gray-300 leading-relaxed">
                                    {trigResult.explanation}
                                </p>
                            </div>
                        )}
                    </div>
                </div>
            )}

            {/* TAB 3: PURE SQL FILE VIEWER */}
            {subTab === 'raw_sql' && (
                <div className="glass-panel p-5 rounded-2xl border border-igBorder space-y-4">
                    <div className="flex items-center justify-between pb-3 border-b border-gray-800">
                        <div className="flex items-center space-x-2">
                            <Icon name="file-code" size={20} className="text-blue-400" />
                            <span className="font-bold text-sm text-white">Standalone SQL Files for Viva Explanation</span>
                        </div>
                        <div className="flex space-x-2">
                            {['transactions.sql', 'triggers.sql', 'schema.sql', 'sample_data.sql'].map(f => (
                                <button
                                    key={f}
                                    onClick={() => setRawSqlFile(f)}
                                    className={`px-3 py-1.5 rounded-lg text-xs font-mono font-semibold transition-all ${
                                        rawSqlFile === f
                                            ? 'bg-blue-600 text-white shadow'
                                            : 'bg-gray-800 text-gray-400 hover:text-white'
                                    }`}
                                >
                                    {f}
                                </button>
                            ))}
                        </div>
                    </div>

                    <pre className="bg-gray-950 p-5 rounded-xl text-xs font-mono text-gray-200 overflow-x-auto border border-gray-800 max-h-[70vh] leading-relaxed">
                        {rawSqlContent || 'Loading SQL file content...'}
                    </pre>
                </div>
            )}
        </div>
    );
}

// =====================================================================
// MODAL COMPONENTS: Create Post, Create Story, Edit Bio, DB Config, New Chat
// =====================================================================
function CreatePostModal({ onClose, onCreated }) {
    const [caption, setCaption] = useState("");
    const [postType, setPostType] = useState("image"); // image, video, carousel, reel
    const [mediaUrls, setMediaUrls] = useState(["https://images.unsplash.com/photo-1517694712202-14dd9538aa97?auto=format&fit=crop&w=1000&q=80"]);
    const [hashtags, setHashtags] = useState("iitindore, coding");
    const [audioTitle, setAudioTitle] = useState("");
    const [audioArtist, setAudioArtist] = useState("");
    const [loading, setLoading] = useState(false);

    const addSlide = () => {
        if (mediaUrls.length < 10) {
            setMediaUrls([...mediaUrls, "https://images.unsplash.com/photo-1507525428034-b723cf961d3e?auto=format&fit=crop&w=1000&q=80"]);
        }
    };

    const updateSlide = (idx, val) => {
        const copy = [...mediaUrls];
        copy[idx] = val;
        setMediaUrls(copy);
    };

    const removeSlide = (idx) => {
        if (mediaUrls.length > 1) {
            setMediaUrls(mediaUrls.filter((_, i) => i !== idx));
        }
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        const tags = hashtags.split(',').map(t => t.trim()).filter(Boolean);
        try {
            const res = await fetch('/api/feed/posts/create', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    caption,
                    post_type: postType,
                    media_urls: mediaUrls,
                    hashtags: tags,
                    audio_title: audioTitle,
                    audio_artist: audioArtist
                })
            });
            const data = await res.json();
            if (data.success) {
                onCreated();
            } else {
                alert(`Error publishing post: ${data.error}`);
            }
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="glass-panel w-full max-w-lg rounded-2xl overflow-hidden border border-igBorder p-6 space-y-4">
                <div className="flex items-center justify-between border-b border-gray-800 pb-3">
                    <h3 className="font-bold text-white flex items-center space-x-2">
                        <Icon name="plus-circle" size={18} className="text-blue-400" />
                        <span>Create New Post (Atomic Transaction)</span>
                    </h3>
                    <button onClick={onClose} className="text-gray-400 hover:text-white">
                        <Icon name="x" size={18} />
                    </button>
                </div>

                <form onSubmit={handleSubmit} className="space-y-4 text-xs">
                    <div>
                        <label className="text-gray-400 font-bold block mb-1">Post Type</label>
                        <select
                            value={postType}
                            onChange={(e) => {
                                const newType = e.target.value;
                                setPostType(newType);
                                if (newType === 'reel' && !audioTitle) {
                                    setAudioTitle("Gym Phonk Beats");
                                }
                                if ((newType === 'video' || newType === 'reel') && mediaUrls[0] && mediaUrls[0].includes('unsplash.com')) {
                                    setMediaUrls(['/static/videos/coding_reel.mp4']);
                                } else if ((newType === 'image' || newType === 'carousel') && mediaUrls[0] && mediaUrls[0].includes('.mp4')) {
                                    setMediaUrls(['https://images.unsplash.com/photo-1517694712202-14dd9538aa97?auto=format&fit=crop&w=1000&q=80']);
                                }
                            }}
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2.5 text-white outline-none"
                        >
                            <option value="image">Single Image</option>
                            <option value="video">Single Video</option>
                            <option value="carousel">Carousel (Multiple Slides)</option>
                            <option value="reel">Reel (Vertical Video + Audio)</option>
                        </select>
                    </div>

                    <div>
                        <label className="text-gray-400 font-bold block mb-1">Media URLs</label>
                        <div className="space-y-2 max-h-36 overflow-y-auto pr-1">
                            {mediaUrls.map((url, idx) => (
                                <div key={idx} className="flex items-center space-x-2">
                                    <input
                                        type="text"
                                        value={url}
                                        onChange={(e) => updateSlide(idx, e.target.value)}
                                        className="flex-1 bg-gray-900 border border-gray-700 rounded-lg p-2 text-white outline-none font-mono text-[11px]"
                                    />
                                    {mediaUrls.length > 1 && (
                                        <button type="button" onClick={() => removeSlide(idx)} className="text-red-400 hover:text-red-300">
                                            <Icon name="trash-2" size={16} />
                                        </button>
                                    )}
                                </div>
                            ))}
                        </div>
                        {postType === 'carousel' && (
                            <button
                                type="button"
                                onClick={addSlide}
                                className="mt-2 text-blue-400 hover:text-blue-300 font-semibold flex items-center space-x-1"
                            >
                                <Icon name="plus" size={14} />
                                <span>Add another slide (order_index {mediaUrls.length})</span>
                            </button>
                        )}
                    </div>

                    {postType === 'reel' && (
                        <div className="grid grid-cols-2 gap-3 bg-gray-900 p-3 rounded-xl border border-gray-800">
                            <div>
                                <label className="text-gray-400 font-bold block mb-1">Audio Track Title</label>
                                <input
                                    type="text"
                                    value={audioTitle}
                                    onChange={(e) => setAudioTitle(e.target.value)}
                                    placeholder="Song title"
                                    className="w-full bg-gray-950 border border-gray-700 rounded-lg p-2 text-white outline-none"
                                />
                            </div>
                            <div>
                                <label className="text-gray-400 font-bold block mb-1">Artist Name</label>
                                <input
                                    type="text"
                                    value={audioArtist}
                                    onChange={(e) => setAudioArtist(e.target.value)}
                                    placeholder="Artist name"
                                    className="w-full bg-gray-950 border border-gray-700 rounded-lg p-2 text-white outline-none"
                                />
                            </div>
                        </div>
                    )}

                    <div>
                        <label className="text-gray-400 font-bold block mb-1">Caption</label>
                        <textarea
                            value={caption}
                            onChange={(e) => setCaption(e.target.value)}
                            placeholder="Write a caption..."
                            rows={3}
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2.5 text-white outline-none"
                        ></textarea>
                    </div>

                    <div>
                        <label className="text-gray-400 font-bold block mb-1">Hashtags (comma separated)</label>
                        <input
                            type="text"
                            value={hashtags}
                            onChange={(e) => setHashtags(e.target.value)}
                            placeholder="iitindore, coding, project"
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2 text-white outline-none font-mono"
                        />
                    </div>

                    <div className="flex justify-end space-x-2 pt-2">
                        <button
                            type="button"
                            onClick={onClose}
                            className="px-4 py-2 rounded-xl bg-gray-800 hover:bg-gray-700 text-gray-300 font-semibold"
                        >
                            Cancel
                        </button>
                        <button
                            type="submit"
                            disabled={loading}
                            className="px-5 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold disabled:opacity-50"
                        >
                            {loading ? "Publishing Transaction..." : "Publish Post"}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}

function CreateStoryModal({ onClose, onCreated }) {
    const [mediaUrl, setMediaUrl] = useState("https://images.unsplash.com/photo-1522071820081-009f0129c71c?auto=format&fit=crop&w=800&q=80");
    const [visibility, setVisibility] = useState("public");
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        try {
            const res = await fetch('/api/feed/stories/create', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ media_url: mediaUrl, visibility })
            });
            const data = await res.json();
            if (data.success) onCreated();
            else alert(data.error);
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="glass-panel w-full max-w-sm rounded-2xl p-5 space-y-4 border border-igBorder">
                <div className="flex items-center justify-between border-b border-gray-800 pb-2">
                    <h3 className="font-bold text-white text-sm">Add New Story (24hr Expiry)</h3>
                    <button onClick={onClose} className="text-gray-400 hover:text-white"><Icon name="x" size={16} /></button>
                </div>
                <form onSubmit={handleSubmit} className="space-y-3 text-xs">
                    <div>
                        <label className="text-gray-400 block mb-1">Image / Media URL</label>
                        <input
                            type="text"
                            value={mediaUrl}
                            onChange={(e) => setMediaUrl(e.target.value)}
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2 text-white outline-none font-mono"
                        />
                    </div>
                    <div>
                        <label className="text-gray-400 block mb-1">Audience Visibility</label>
                        <select
                            value={visibility}
                            onChange={(e) => setVisibility(e.target.value)}
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2 text-white outline-none"
                        >
                            <option value="public">Public (All Followers)</option>
                            <option value="close_friends">Close Friends Only 🟢</option>
                        </select>
                    </div>
                    <div className="flex justify-end space-x-2 pt-2">
                        <button type="button" onClick={onClose} className="px-3 py-1.5 rounded-lg bg-gray-800 text-gray-300">Cancel</button>
                        <button type="submit" disabled={loading} className="px-4 py-1.5 rounded-lg bg-pink-600 hover:bg-pink-500 text-white font-bold">
                            {loading ? "Adding..." : "Share Story"}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}

function StoryViewerModal({ story, onClose }) {
    useEffect(() => {
        // Record view in Story_View table
        fetch(`/api/feed/stories/view/${story.story_id}`, { method: 'POST' });
    }, [story]);

    return (
        <div className="fixed inset-0 bg-black/95 z-50 flex items-center justify-center p-4" onClick={onClose}>
            <div className="relative max-w-sm w-full aspect-[9/16] rounded-2xl overflow-hidden bg-black border border-gray-800" onClick={(e) => e.stopPropagation()}>
                <img src={story.media_url} onError={handleImgError} className="w-full h-full object-cover" />
                <div className="absolute top-4 left-4 right-4 flex items-center justify-between text-white drop-shadow">
                    <div className="flex items-center space-x-2">
                        <span className="font-bold text-xs">@{story.username}</span>
                        {story.visibility === 'close_friends' && (
                            <span className="text-[10px] bg-emerald-500 text-white px-2 py-0.5 rounded-full font-bold">Close Friends</span>
                        )}
                    </div>
                    <button onClick={onClose} className="text-white hover:text-gray-300"><Icon name="x" size={20} /></button>
                </div>
            </div>
        </div>
    );
}

function EditBioModal({ currentBio, onClose, onUpdated }) {
    const [bio, setBio] = useState(currentBio);
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        try {
            const res = await fetch('/api/auth/update_bio', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ bio })
            });
            const data = await res.json();
            if (data.success) onUpdated();
            else alert(data.error);
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="glass-panel w-full max-w-sm rounded-2xl p-5 space-y-4 border border-igBorder">
                <div className="flex items-center justify-between border-b border-gray-800 pb-2">
                    <h3 className="font-bold text-white text-sm">Edit User Bio</h3>
                    <button onClick={onClose} className="text-gray-400 hover:text-white"><Icon name="x" size={16} /></button>
                </div>
                <form onSubmit={handleSubmit} className="space-y-3 text-xs">
                    <div>
                        <label className="text-gray-400 block mb-1">Bio Text (max 150 chars)</label>
                        <textarea
                            value={bio}
                            onChange={(e) => setBio(e.target.value)}
                            maxLength={150}
                            rows={3}
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2.5 text-white outline-none"
                        ></textarea>
                    </div>
                    <div className="flex justify-end space-x-2 pt-2">
                        <button type="button" onClick={onClose} className="px-3 py-1.5 rounded-lg bg-gray-800 text-gray-300">Cancel</button>
                        <button type="submit" disabled={loading} className="px-4 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-bold">
                            {loading ? "Saving..." : "Save Bio"}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}

function DbConfigModal({ onClose, onUpdated, dbStatus }) {
    const [host, setHost] = useState(dbStatus.info?.host || "127.0.0.1");
    const [port, setPort] = useState(dbStatus.info?.port || 3306);
    const [user, setUser] = useState(dbStatus.info?.user || "root");
    const [password, setPassword] = useState("");
    const [database, setDatabase] = useState(dbStatus.info?.database_name || "insta_db");
    const [testing, setTesting] = useState(false);
    const [testResult, setTestResult] = useState(null);
    const [migrating, setMigrating] = useState(false);
    const [migrateResult, setMigrateResult] = useState(null);

    const handleSaveAndTest = async (e) => {
        e.preventDefault();
        setTesting(true);
        setTestResult(null);
        try {
            const res = await fetch('/api/system/config', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ host, port, user, password, database })
            });
            const data = await res.json();
            setTestResult(data.connection);
            onUpdated();
        } catch (err) {
            console.error(err);
        } finally {
            setTesting(false);
        }
    };

    const handleRunMigrations = async () => {
        setMigrating(true);
        setMigrateResult(null);
        try {
            const res = await fetch('/api/system/init-db', { method: 'POST' });
            const data = await res.json();
            setMigrateResult(data);
            onUpdated();
        } catch (err) {
            console.error(err);
        } finally {
            setMigrating(false);
        }
    };

    return (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="glass-panel w-full max-w-md rounded-2xl p-6 space-y-4 border border-igBorder">
                <div className="flex items-center justify-between border-b border-gray-800 pb-3">
                    <div className="flex items-center space-x-2">
                        <Icon name="database" size={20} className="text-emerald-400" />
                        <h3 className="font-bold text-white text-sm">MySQL Database Configuration</h3>
                    </div>
                    <button onClick={onClose} className="text-gray-400 hover:text-white"><Icon name="x" size={18} /></button>
                </div>

                <form onSubmit={handleSaveAndTest} className="space-y-3 text-xs">
                    <div className="grid grid-cols-2 gap-3">
                        <div>
                            <label className="text-gray-400 font-bold block mb-1">Host</label>
                            <input
                                type="text"
                                value={host}
                                onChange={(e) => setHost(e.target.value)}
                                className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2 text-white outline-none"
                            />
                        </div>
                        <div>
                            <label className="text-gray-400 font-bold block mb-1">Port</label>
                            <input
                                type="number"
                                value={port}
                                onChange={(e) => setPort(Number(e.target.value))}
                                className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2 text-white outline-none"
                            />
                        </div>
                    </div>

                    <div className="grid grid-cols-2 gap-3">
                        <div>
                            <label className="text-gray-400 font-bold block mb-1">User</label>
                            <input
                                type="text"
                                value={user}
                                onChange={(e) => setUser(e.target.value)}
                                className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2 text-white outline-none"
                            />
                        </div>
                        <div>
                            <label className="text-gray-400 font-bold block mb-1">Root Password</label>
                            <input
                                type="password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                                placeholder="Enter MySQL root password"
                                className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2 text-white outline-none"
                            />
                        </div>
                    </div>

                    <div>
                        <label className="text-gray-400 font-bold block mb-1">Database Name</label>
                        <input
                            type="text"
                            value={database}
                            onChange={(e) => setDatabase(e.target.value)}
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2 text-white outline-none"
                        />
                    </div>

                    <div className="flex items-center space-x-2 pt-2">
                        <button
                            type="submit"
                            disabled={testing}
                            className="flex-1 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white font-bold py-2 rounded-xl transition-all"
                        >
                            {testing ? "Testing Connection..." : "Save & Test Connection"}
                        </button>
                    </div>
                </form>

                {testResult && (
                    <div className={`p-3 rounded-xl border text-xs font-mono ${
                        testResult.connected ? 'bg-emerald-950/40 border-emerald-800 text-emerald-300' : 'bg-red-950/40 border-red-800 text-red-300'
                    }`}>
                        {testResult.connected ? (
                            <div>
                                <b>Connected to MySQL {testResult.server_info}!</b>
                                <div className="text-[11px] mt-1 text-gray-300">
                                    Database `{testResult.database_name}` {testResult.database_exists ? 'found & ready.' : 'not created yet. Run scripts below!'}
                                </div>
                            </div>
                        ) : (
                            <div>
                                <b>Connection Failed:</b> {testResult.error}
                            </div>
                        )}
                    </div>
                )}

                {/* Auto-Init Database Button */}
                <div className="pt-2 border-t border-gray-800">
                    <button
                        type="button"
                        onClick={handleRunMigrations}
                        disabled={migrating}
                        className="w-full bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 disabled:opacity-50 text-white font-bold text-xs py-2.5 rounded-xl shadow-lg transition-all"
                    >
                        {migrating ? "Executing 00_run_all.sql..." : "Execute All Scripts (01_schema -> 04_queries)"}
                    </button>
                    {migrateResult && (
                        <div className="mt-2 text-xs font-mono text-emerald-300 bg-gray-900 p-2.5 rounded-lg border border-gray-800">
                            {migrateResult.message}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

function NewChatModal({ allUsers, onClose, onCreated }) {
    const [selectedUserIds, setSelectedUserIds] = useState([]);
    const [initialMsg, setInitialMsg] = useState("");
    const [loading, setLoading] = useState(false);

    const toggleSelect = (uid) => {
        if (selectedUserIds.includes(uid)) {
            setSelectedUserIds(selectedUserIds.filter(id => id !== uid));
        } else {
            setSelectedUserIds([...selectedUserIds, uid]);
        }
    };

    const handleCreate = async (e) => {
        e.preventDefault();
        if (selectedUserIds.length === 0) return;
        setLoading(true);
        try {
            const res = await fetch('/api/chat/create', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    participant_ids: selectedUserIds,
                    initial_message: initialMsg
                })
            });
            const data = await res.json();
            if (data.success) onCreated(data.conversation_id);
            else alert(data.error);
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
            <div className="glass-panel w-full max-w-sm rounded-2xl p-5 space-y-4 border border-igBorder">
                <div className="flex items-center justify-between border-b border-gray-800 pb-2">
                    <h3 className="font-bold text-white text-sm">New Direct Message</h3>
                    <button onClick={onClose} className="text-gray-400 hover:text-white"><Icon name="x" size={16} /></button>
                </div>
                <form onSubmit={handleCreate} className="space-y-3 text-xs">
                    <div>
                        <label className="text-gray-400 block mb-1">Select Participants (1 for DM, multiple for Group)</label>
                        <div className="space-y-1.5 max-h-40 overflow-y-auto">
                            {allUsers.map(u => {
                                const selected = selectedUserIds.includes(u.user_id);
                                return (
                                    <div
                                        key={u.user_id}
                                        onClick={() => toggleSelect(u.user_id)}
                                        className={`p-2 rounded-lg flex items-center justify-between cursor-pointer border ${
                                            selected ? 'bg-blue-900/40 border-blue-500 text-white' : 'bg-gray-900 border-gray-800 text-gray-300'
                                        }`}
                                    >
                                        <div className="flex items-center space-x-2">
                                            <div className="w-6 h-6 rounded-full bg-gray-700 flex items-center justify-center text-[10px] uppercase font-bold">
                                                {u.username[0]}
                                            </div>
                                            <span>@{u.username}</span>
                                        </div>
                                        {selected && <Icon name="check" size={14} className="text-blue-400" />}
                                    </div>
                                );
                            })}
                        </div>
                    </div>
                    <div>
                        <label className="text-gray-400 block mb-1">First Message (Optional)</label>
                        <input
                            type="text"
                            value={initialMsg}
                            onChange={(e) => setInitialMsg(e.target.value)}
                            placeholder="Type a greeting..."
                            className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2 text-white outline-none"
                        />
                    </div>
                    <div className="flex justify-end space-x-2 pt-2">
                        <button type="button" onClick={onClose} className="px-3 py-1.5 rounded-lg bg-gray-800 text-gray-300">Cancel</button>
                        <button type="submit" disabled={selectedUserIds.length === 0 || loading} className="px-4 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-bold disabled:opacity-50">
                            {loading ? "Creating..." : "Start Chat"}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}

// Render React App
const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(<App />);
