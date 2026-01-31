import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { motion } from 'framer-motion';
import { Users, Star, TrendingUp, BookOpen, ArrowLeft } from 'lucide-react';

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";


const UserProfiles = ({ onBack }) => {
    const [users, setUsers] = useState([]);
    const [selectedUser, setSelectedUser] = useState(null);
    const [userDetails, setUserDetails] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        loadUsers();
    }, []);

    const loadUsers = async () => {
        try {
            const res = await axios.get(`${API_URL}/users`);
            setUsers(res.data);
        } catch (err) {
            console.error("Failed to load users", err);
        } finally {
            setLoading(false);
        }
    };

    const loadUserDetails = async (userId) => {
        try {
            const res = await axios.get(`${API_URL}/users/${userId}`);
            setUserDetails(res.data);
            setSelectedUser(userId);
        } catch (err) {
            console.error("Failed to load user details", err);
        }
    };

    const renderStars = (rating) => {
        return Array.from({ length: 5 }, (_, i) => (
            <Star
                key={i}
                className={`w-4 h-4 ${i < rating ? 'fill-yellow-400 text-yellow-400' : 'text-gray-300'}`}
            />
        ));
    };

    if (selectedUser && userDetails) {
        return (
            <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="w-full max-w-4xl mx-auto"
            >
                <button
                    onClick={() => { setSelectedUser(null); setUserDetails(null); }}
                    className="flex items-center gap-2 mb-6 text-muted-foreground hover:text-foreground transition-colors"
                >
                    <ArrowLeft className="w-4 h-4" />
                    Back to Users
                </button>

                <div className="bg-muted/5 border border-border rounded-2xl p-4 sm:p-8 mb-6">
                    <div className="flex flex-col sm:flex-row items-start justify-between gap-6 mb-6">
                        <div>
                            <h2 className="font-serif text-2xl sm:text-3xl mb-1">{userDetails.profile.name}</h2>
                            <div className="text-[10px] text-muted-foreground mb-3 font-mono">ID: {userDetails.profile.user_id}</div>
                            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-muted-foreground">
                                <span>{userDetails.profile.age_group} years</span>
                                <span className="hidden sm:inline">•</span>
                                <span>{userDetails.profile.prior_experience}</span>
                            </div>
                        </div>
                        <div className="sm:text-right">
                            <div className="flex items-center sm:justify-end gap-2 mb-1">
                                <Star className="w-5 h-5 fill-yellow-400 text-yellow-400" />
                                <span className="text-2xl font-bold">{userDetails.profile.avg_rating.toFixed(1)}</span>
                            </div>
                            <div className="text-xs text-muted-foreground">Average Rating</div>
                        </div>
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-6 pt-6 border-t border-border">
                        <div>
                            <div className="text-xs uppercase tracking-wider text-muted-foreground mb-1">Goal</div>
                            <div className="font-medium text-sm sm:text-base">{userDetails.profile.learning_goal}</div>
                        </div>
                        <div>
                            <div className="text-xs uppercase tracking-wider text-muted-foreground mb-1">Interest</div>
                            <div className="font-medium text-sm sm:text-base">{userDetails.profile.topic_interest.replace('_', ' ')}</div>
                        </div>
                        <div>
                            <div className="text-xs uppercase tracking-wider text-muted-foreground mb-1">Interactions</div>
                            <div className="font-medium text-sm sm:text-base">{userDetails.profile.total_interactions}</div>
                        </div>
                    </div>
                </div>

                <h3 className="font-serif text-2xl mb-4">Recent Activity</h3>
                <div className="space-y-3">
                    {userDetails.recent_ratings.map((rating, idx) => (
                        <motion.div
                            key={idx}
                            initial={{ opacity: 0, x: -10 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: Math.min(idx * 0.03, 0.2) }}
                            className="bg-muted/5 border border-border rounded-xl p-4 hover:bg-muted/10 transition-colors"
                        >
                            <div className="flex items-start justify-between">
                                <div className="flex-1">
                                    <h4 className="font-medium mb-1">{rating.title}</h4>
                                    <div className="flex items-center gap-3 text-xs text-muted-foreground">
                                        <span className="px-2 py-1 bg-background rounded">{rating.topic.replace('_', ' ')}</span>
                                        <span>{new Date(rating.timestamp).toLocaleDateString()}</span>
                                    </div>
                                </div>
                                <div className="flex items-center gap-1">
                                    {renderStars(rating.rating)}
                                </div>
                            </div>
                        </motion.div>
                    ))}
                </div>
            </motion.div >
        );
    }

    return (
        <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="w-full"
        >
            <div className="flex flex-col sm:flex-row items-start sm:items-end justify-between mb-8 sm:mb-12 pb-6 sm:pb-8 border-b border-border/60 gap-6">
                <div>
                    <div className="text-xs font-bold tracking-[0.2em] uppercase text-primary mb-2 sm:mb-4 opacity-60">Directory</div>
                    <h2 className="font-serif text-3xl sm:text-5xl md:text-6xl mb-3 tracking-tight">Learner Library</h2>
                    <p className="text-base sm:text-lg text-muted-foreground/80 font-light">Browse learner profiles and their ratings</p>
                </div>
                <button
                    onClick={onBack}
                    className="w-full sm:w-auto px-8 py-3 rounded-full border border-border hover:bg-foreground hover:text-background transition-all text-sm font-medium flex items-center justify-center gap-2 group"
                >
                    <ArrowLeft className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
                    Back to Pathfinder
                </button>
            </div>

            {loading ? (
                <div className="text-center py-20 text-muted-foreground">Loading profiles...</div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {users.map((user, idx) => (
                        <motion.button
                            key={user.user_id}
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: Math.min(idx * 0.04, 0.2) }}
                            onClick={() => loadUserDetails(user.user_id)}
                            className="text-left bg-muted/5 border border-border rounded-xl p-6 hover:bg-muted/10 hover:border-primary/20 transition-all group"
                        >
                            <div className="flex items-start justify-between mb-4">
                                <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center">
                                    <Users className="w-6 h-6 text-primary" />
                                </div>
                                <div className="flex items-center gap-1">
                                    <Star className="w-4 h-4 fill-yellow-400 text-yellow-400" />
                                    <span className="font-bold">{user.avg_rating.toFixed(1)}</span>
                                </div>
                            </div>

                            <h3 className="font-serif text-xl mb-1 group-hover:text-primary transition-colors">
                                {user.name}
                            </h3>
                            <div className="text-[10px] text-muted-foreground/60 mb-3 font-mono">{user.user_id}</div>

                            <div className="space-y-1 text-sm text-muted-foreground mb-4">
                                <div className="flex items-center gap-2">
                                    <TrendingUp className="w-3 h-3" />
                                    {user.prior_experience}
                                </div>
                                <div className="flex items-center gap-2">
                                    <BookOpen className="w-3 h-3" />
                                    {user.total_interactions} interactions
                                </div>
                            </div>

                            <div className="pt-4 border-t border-border">
                                <div className="text-xs uppercase tracking-wider text-muted-foreground mb-1">Goal</div>
                                <div className="text-sm font-medium">{user.learning_goal}</div>
                            </div>
                        </motion.button>
                    ))}
                </div>
            )}
        </motion.div>
    );
};

export default UserProfiles;
