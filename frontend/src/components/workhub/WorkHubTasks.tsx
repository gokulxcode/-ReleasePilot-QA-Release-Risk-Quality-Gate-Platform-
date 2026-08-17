import React, { useEffect, useState } from 'react';
import { CheckSquare, Plus, MessageSquare, AlertCircle, ArrowRight, User } from 'lucide-react';
import { workhubApi } from '../../services/api';
import { Task, Comment } from '../../types';

interface WorkHubTasksProps {
  user: any;
}

export const WorkHubTasks: React.FC<WorkHubTasksProps> = ({ user }) => {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [projects, setProjects] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [selectedTask, setSelectedTask] = useState<Task | null>(null);
  const [comments, setComments] = useState<Comment[]>([]);
  const [newCommentText, setNewCommentText] = useState('');
  
  // Task form fields
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [projectId, setProjectId] = useState<number>(1);
  const [priority, setPriority] = useState('MEDIUM');
  const [feedbackMsg, setFeedbackMsg] = useState<{ text: string; isError: boolean } | null>(null);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [tRes, pRes] = await Promise.all([
        workhubApi.getTasks(),
        workhubApi.getProjects()
      ]);
      setTasks(tRes.data);
      setProjects(pRes.data);
      if (pRes.data.length > 0) setProjectId(pRes.data[0].id);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    setFeedbackMsg(null);
    try {
      await workhubApi.createTask({
        title,
        description,
        project_id: Number(projectId),
        priority,
        status: 'TODO'
      });
      setShowCreateModal(false);
      setTitle('');
      setDescription('');
      setFeedbackMsg({ text: "Task created and notification emitted!", isError: false });
      loadData();
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      const msg = typeof detail === 'object' ? `${detail.code}: ${detail.message}` : (err.response?.data?.message || err.message);
      setFeedbackMsg({ text: `Task Creation Failed: ${msg}`, isError: true });
    }
  };

  const handleUpdateStatus = async (taskId: number, newStatus: string) => {
    try {
      await workhubApi.updateTask(taskId, { status: newStatus });
      loadData();
    } catch (err: any) {
      console.error(err);
    }
  };

  const handleOpenComments = async (task: Task) => {
    setSelectedTask(task);
    try {
      const res = await workhubApi.getTaskComments(task.id);
      setComments(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTask || !newCommentText.trim()) return;
    try {
      await workhubApi.addComment(selectedTask.id, newCommentText);
      setNewCommentText('');
      const res = await workhubApi.getTaskComments(selectedTask.id);
      setComments(res.data);
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      const msg = typeof detail === 'object' ? `${detail.code}: ${detail.message}` : err.message;
      alert(`Comment Error: ${msg}`);
    }
  };

  const columns = [
    { id: 'TODO', label: 'To Do', color: 'slate' },
    { id: 'IN_PROGRESS', label: 'In Progress', color: 'sky' },
    { id: 'DONE', label: 'Completed', color: 'emerald' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <CheckSquare className="w-5 h-5 text-emerald-400" />
            Task Management (Kanban)
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">Tasks, Priorities, and Collaboration Comments</p>
        </div>
        <button
          onClick={() => setShowCreateModal(true)}
          className="flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold transition-all shadow-md shadow-emerald-600/20"
        >
          <Plus className="w-4 h-4" />
          Create Task
        </button>
      </div>

      {feedbackMsg && (
        <div className={`p-3 rounded-lg border text-xs font-semibold ${
          feedbackMsg.isError
            ? 'bg-rose-500/10 border-rose-500/30 text-rose-400'
            : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
        }`}>
          {feedbackMsg.text}
        </div>
      )}

      {/* Kanban Board Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {columns.map((col) => {
          const colTasks = tasks.filter((t) => t.status === col.id);
          return (
            <div key={col.id} className="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 flex flex-col min-h-[500px]">
              <div className="flex items-center justify-between pb-3 mb-3 border-b border-slate-800">
                <div className="flex items-center gap-2">
                  <span className={`w-2.5 h-2.5 rounded-full ${
                    col.id === 'DONE' ? 'bg-emerald-400' : col.id === 'IN_PROGRESS' ? 'bg-sky-400' : 'bg-slate-400'
                  }`} />
                  <span className="text-xs font-bold text-white uppercase tracking-wider">{col.label}</span>
                </div>
                <span className="px-2 py-0.5 rounded-full bg-slate-800 text-[10px] font-bold text-slate-400">
                  {colTasks.length}
                </span>
              </div>

              <div className="space-y-3 flex-1 overflow-y-auto">
                {colTasks.map((t) => (
                  <div
                    key={t.id}
                    className="p-4 rounded-xl bg-slate-950 border border-slate-800/80 hover:border-slate-700 transition-all shadow-sm flex flex-col justify-between"
                  >
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <span className="text-[10px] font-mono text-slate-500 font-semibold">#{t.id}</span>
                        <span className={`px-2 py-0.5 rounded text-[9px] font-extrabold uppercase ${
                          t.priority === 'CRITICAL' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                          t.priority === 'HIGH' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                          'bg-slate-800 text-slate-400'
                        }`}>
                          {t.priority}
                        </span>
                      </div>
                      <h4 className="text-xs font-bold text-white mt-1.5">{t.title}</h4>
                      <p className="text-[11px] text-slate-400 mt-1 line-clamp-2">{t.description}</p>
                      <p className="text-[10px] text-sky-400/90 font-medium mt-2">Project: {t.project_name}</p>
                    </div>

                    <div className="mt-3 pt-2.5 border-t border-slate-900 flex items-center justify-between text-[11px]">
                      <div className="flex items-center gap-1.5 text-slate-400">
                        <User className="w-3 h-3 text-slate-500" />
                        <span className="text-[10px]">{t.assigned_to_name || 'Unassigned'}</span>
                      </div>

                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => handleOpenComments(t)}
                          className="p-1 rounded hover:bg-slate-800 text-slate-400 hover:text-white transition-all flex items-center gap-1 text-[10px]"
                        >
                          <MessageSquare className="w-3 h-3" />
                        </button>
                        
                        {/* Status Mover */}
                        {col.id === 'TODO' && (
                          <button
                            onClick={() => handleUpdateStatus(t.id, 'IN_PROGRESS')}
                            className="text-[10px] font-bold text-sky-400 hover:underline"
                          >
                            Start &rarr;
                          </button>
                        )}
                        {col.id === 'IN_PROGRESS' && (
                          <button
                            onClick={() => handleUpdateStatus(t.id, 'DONE')}
                            className="text-[10px] font-bold text-emerald-400 hover:underline"
                          >
                            Complete &rarr;
                          </button>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {/* Create Task Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
          <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl">
            <h3 className="text-base font-bold text-white mb-1">Create New Task</h3>
            <p className="text-xs text-slate-400 mb-4">Emits automated notification on assignment.</p>

            <form onSubmit={handleCreateTask} className="space-y-3">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Task Title</label>
                <input
                  type="text"
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Verify Playwright cross-browser tests"
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Project</label>
                <select
                  value={projectId}
                  onChange={(e) => setProjectId(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-emerald-500"
                >
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Priority</label>
                <select
                  value={priority}
                  onChange={(e) => setPriority(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-emerald-500"
                >
                  <option value="LOW">LOW</option>
                  <option value="MEDIUM">MEDIUM</option>
                  <option value="HIGH">HIGH</option>
                  <option value="CRITICAL">CRITICAL</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Description</label>
                <textarea
                  rows={2}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Acceptance criteria and steps..."
                  className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-emerald-500"
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-3">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold text-slate-400 hover:bg-slate-800"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white shadow-md shadow-emerald-600/20"
                >
                  Create Task
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Task Comments Drawer */}
      {selectedTask && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
          <div className="w-full max-w-lg bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl flex flex-col max-h-[85vh]">
            <div className="flex items-start justify-between pb-3 border-b border-slate-800">
              <div>
                <span className="text-[10px] font-mono text-slate-500 font-bold">TASK #{selectedTask.id}</span>
                <h3 className="text-sm font-bold text-white">{selectedTask.title}</h3>
              </div>
              <button
                onClick={() => setSelectedTask(null)}
                className="text-slate-400 hover:text-white text-xs font-bold"
              >
                ✕
              </button>
            </div>

            <div className="flex-1 overflow-y-auto py-4 space-y-3">
              {comments.length === 0 ? (
                <p className="text-xs text-slate-500 text-center py-6">No comments on this task yet.</p>
              ) : (
                comments.map((c) => (
                  <div key={c.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                    <div className="flex items-center justify-between text-[11px] font-semibold text-slate-400 mb-1">
                      <span className="text-sky-400">{c.author_name}</span>
                      <span className="text-[10px] text-slate-600">{new Date(c.created_at).toLocaleTimeString()}</span>
                    </div>
                    <p className="text-slate-200">{c.content}</p>
                  </div>
                ))
              )}
            </div>

            <form onSubmit={handleAddComment} className="pt-3 border-t border-slate-800 flex gap-2">
              <input
                type="text"
                required
                value={newCommentText}
                onChange={(e) => setNewCommentText(e.target.value)}
                placeholder="Add a comment (max 2000 chars)..."
                className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs text-white focus:outline-none focus:border-emerald-500"
              />
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white"
              >
                Post
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
