"use client";

import { useCallback, useEffect, useState } from "react";
import { api, formatNumber, timeAgo } from "@/lib/api";
import type { Project, ProjectMemory } from "@/lib/types";
import { Empty, ErrorNote, Panel } from "./ui";

export default function ProjectsPanel({
  apiKey,
  projects,
  onProjectsChanged,
}: {
  apiKey: string;
  projects: Project[];
  onProjectsChanged: () => void;
}) {
  const [selectedId, setSelectedId] = useState("");
  const [memory, setMemory] = useState<ProjectMemory | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [newName, setNewName] = useState("");
  const [noteTitle, setNoteTitle] = useState("");
  const [noteBody, setNoteBody] = useState("");

  const loadMemory = useCallback(
    async (id: string) => {
      if (!id) {
        setMemory(null);
        return;
      }
      try {
        const data = await api<ProjectMemory>(`/api/projects/${id}/memory`, { key: apiKey });
        setMemory(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Could not load project memory");
      }
    },
    [apiKey],
  );

  useEffect(() => {
    if (!selectedId && projects.length > 0) setSelectedId(projects[0].id);
  }, [projects, selectedId]);

  useEffect(() => {
    void loadMemory(selectedId);
  }, [selectedId, loadMemory]);

  async function createProject() {
    if (newName.trim().length < 2) {
      setError("Give the project a name.");
      return;
    }
    try {
      const data = await api<{ id: string }>("/api/projects", {
        method: "POST",
        key: apiKey,
        body: { name: newName.trim(), description: "" },
      });
      setNewName("");
      onProjectsChanged();
      setSelectedId(data.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create the project");
    }
  }

  async function addNote() {
    if (!selectedId || noteTitle.trim() === "" || noteBody.trim() === "") {
      setError("A note needs a title and a body.");
      return;
    }
    try {
      await api(`/api/projects/${selectedId}/notes`, {
        method: "POST",
        key: apiKey,
        body: { title: noteTitle.trim(), body: noteBody.trim(), tags: "" },
      });
      setNoteTitle("");
      setNoteBody("");
      await loadMemory(selectedId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the note");
    }
  }

  async function deleteNote(noteId: string) {
    if (!selectedId) return;
    try {
      await api(`/api/projects/${selectedId}/notes/${noteId}`, { method: "DELETE", key: apiKey });
      await loadMemory(selectedId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete the note");
    }
  }

  return (
    <div className="space-y-5">
      <Panel
        title="Project workspace"
        description="Projects keep their own notes, calculation history and documents in the local database. Any note can be deleted by you, permanently."
      >
        <div className="grid gap-4 sm:grid-cols-[1fr_1fr]">
          <label className="block">
            <span className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Open project</span>
            <select value={selectedId} onChange={(e) => setSelectedId(e.target.value)} className="field mt-2">
              {projects.length === 0 ? <option value="">No projects yet</option> : null}
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </label>
          <div>
            <span className="text-xs uppercase tracking-[0.14em] text-pearl-dim">New project</span>
            <div className="mt-2 flex gap-2">
              <input
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="Project name"
                className="field"
                aria-label="New project name"
              />
              <button type="button" className="btn btn-ghost shrink-0" onClick={createProject}>
                Create
              </button>
            </div>
          </div>
        </div>
        {error ? <ErrorNote message={error} /> : null}
      </Panel>

      {memory ? (
        <>
          <Panel
            title={memory.project.name}
            description={memory.project.description || "No description yet."}
            action={
              <span className="mono text-xs text-pearl-dim">
                {memory.summary.notes} notes · {memory.summary.calculations} calculations ·{" "}
                {memory.summary.documents} documents
              </span>
            }
          >
            <div className="grid gap-3 sm:grid-cols-3">
              {[
                ["Notes", memory.summary.notes],
                ["Calculations", memory.summary.calculations],
                ["Documents", memory.summary.documents],
              ].map(([label, value]) => (
                <div key={String(label)} className="rounded-lg border border-white/10 bg-black/20 p-3">
                  <p className="text-[11px] uppercase tracking-[0.14em] text-pearl-dim">{label}</p>
                  <p className="mono mt-1 text-lg text-pearl">{String(value)}</p>
                </div>
              ))}
            </div>

            <div className="mt-5">
              <p className="text-xs uppercase tracking-[0.14em] text-pearl-dim">Add a note</p>
              <div className="mt-2 space-y-2">
                <input
                  value={noteTitle}
                  onChange={(e) => setNoteTitle(e.target.value)}
                  placeholder="Title"
                  aria-label="Note title"
                  className="field"
                />
                <textarea
                  value={noteBody}
                  onChange={(e) => setNoteBody(e.target.value)}
                  placeholder="What should the project remember?"
                  aria-label="Note body"
                  rows={3}
                  className="field resize-y"
                />
                <button type="button" className="btn btn-primary" onClick={addNote}>
                  Save note
                </button>
              </div>
            </div>
          </Panel>

          <Panel title="Memory">
            {memory.notes.length === 0 && memory.calculations.length === 0 ? (
              <Empty>No memory stored for this project yet.</Empty>
            ) : (
              <ul className="space-y-3">
                {memory.notes.map((note) => (
                  <li key={note.id} className="rounded-xl border border-white/10 bg-black/20 p-4">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="text-sm font-medium text-pearl">{note.title}</p>
                        <p className="mt-1 text-sm text-pearl-dim">{note.body}</p>
                        <p className="mt-2 text-[11px] uppercase tracking-[0.14em] text-pearl-dim">
                          note · {timeAgo(note.created_at)}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => deleteNote(note.id)}
                        className="btn btn-ghost shrink-0 px-3 py-1.5 text-xs"
                        aria-label={`Delete note ${note.title}`}
                      >
                        Delete
                      </button>
                    </div>
                  </li>
                ))}
                {memory.calculations.map((calc) => (
                  <li key={calc.id} className="rounded-xl border border-white/10 bg-black/20 p-4">
                    <p className="mono text-sm text-pearl">
                      {calc.formula_id} → {formatNumber(calc.result)} {calc.unit}
                    </p>
                    <p className="mt-1 text-xs text-pearl-dim">
                      solved for {calc.target} · {timeAgo(calc.created_at)}
                    </p>
                  </li>
                ))}
              </ul>
            )}
          </Panel>
        </>
      ) : null}
    </div>
  );
}
