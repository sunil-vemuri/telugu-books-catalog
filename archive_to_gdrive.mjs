#!/usr/bin/env node
/**
 * Server-side archive of all 3,446 Telugu books into Google Drive via `gdrive` CLI.
 *
 * Uses `gdrive mutate mkdir` + `gdrive mutate cp` (0 upload bandwidth, 0 local disk).
 * Resumable via checkpointed state JSON (`archive_drive_ids.json`).
 */

import { execFile } from 'node:child_process';
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { promisify } from 'node:util';

const execFileAsync = promisify(execFile);

function parseArgs(argv) {
  const args = {
    catalog: 'telugu_books_catalog.json',
    state: 'archive_drive_ids.json',
    concurrency: 5,
    rootId: '1S9VNf5x6MooqCltbE3SFeye0wkbV0VO6',
  };
  for (let i = 2; i < argv.length; i++) {
    if (argv[i] === '--catalog') args.catalog = argv[++i];
    else if (argv[i] === '--state') args.state = argv[++i];
    else if (argv[i] === '--concurrency') args.concurrency = Number(argv[++i]);
    else if (argv[i] === '--root-id') args.rootId = argv[++i];
  }
  return args;
}

function safeFilename(book) {
  const no = String(book.catalog_no).padStart(4, '0');
  const clean = book.english_title.replace(/[/\\:*?"<>|]+/g, '-').trim().slice(0, 120);
  return `${no}_${clean}.pdf`;
}

async function runGdrive(gdArgs, retries = 3) {
  for (let attempt = 1; attempt <= retries; attempt++) {
    try {
      const { stdout, stderr } = await execFileAsync('gdrive', gdArgs, {
        maxBuffer: 4 * 1024 * 1024,
        timeout: 45000,
      });
      return { ok: true, stdout: stdout.trim(), stderr: stderr.trim() };
    } catch (err) {
      const msg = (err.stderr || err.stdout || err.message || '').toString().trim();
      if (attempt < retries && /429|rate|limit|500|502|503|504|timeout|ETIMEDOUT|ECONNRESET/i.test(msg)) {
        await new Promise((r) => setTimeout(r, 1500 * attempt * attempt));
        continue;
      }
      return { ok: false, error: msg };
    }
  }
  return { ok: false, error: 'Max retries exceeded' };
}

function extractId(text) {
  const m = text.match(/\(ID:\s*([A-Za-z0-9_-]+)\)/);
  if (m) return m[1];
  try {
    const j = JSON.parse(text);
    if (j && j.id) return j.id;
  } catch (_) {}
  return null;
}

async function main() {
  const opts = parseArgs(process.argv);
  const books = JSON.parse(readFileSync(opts.catalog, 'utf8'));

  let state = {
    root_folder_name: 'Telugu Books Catalog Archive',
    root_folder_id: opts.rootId,
    category_folders: {
      'Bhagavad Gita': '1Ml2nhJsTMwXZMpHyiD0f3FLneyjvJGXh',
    },
    books: {
      '1039': '1_9F_KHfR2MOVqHQ5zpqUiBqC0--cSmqG',
    },
    failed: {},
  };

  if (existsSync(opts.state)) {
    const prev = JSON.parse(readFileSync(opts.state, 'utf8'));
    state = {
      ...state,
      ...prev,
      category_folders: { ...state.category_folders, ...(prev.category_folders || {}) },
      books: { ...state.books, ...(prev.books || {}) },
      failed: { ...(prev.failed || {}) },
    };
  }

  const saveState = () => {
    state.updated_at_utc = new Date().toISOString();
    state.archived_count = Object.keys(state.books).length;
    state.failed_count = Object.keys(state.failed).length;
    writeFileSync(opts.state, JSON.stringify(state, null, 2), 'utf8');
  };

  // 1. Ensure all 34 category folders exist under root_folder_id
  const categories = [...new Set(books.map((b) => b.category_en))];
  console.log(`Ensuring ${categories.length} category folders in Drive (${state.root_folder_id})...`);
  for (const cat of categories) {
    if (state.category_folders[cat]) continue;
    const res = await runGdrive(['mutate', 'mkdir', cat, '--parent', state.root_folder_id]);
    if (!res.ok) {
      console.error(`Failed mkdir ${cat}: ${res.error}`);
      process.exit(1);
    }
    const id = extractId(res.stdout);
    if (!id) {
      console.error(`Could not parse folder ID for ${cat}: ${res.stdout}`);
      process.exit(1);
    }
    state.category_folders[cat] = id;
    saveState();
  }
  console.log(`All ${categories.length} category folders ready.`);

  // 2. Server-side copy all remaining books with bounded concurrency
  const pending = books.filter((b) => !state.books[String(b.catalog_no)]);
  console.log(
    `Books total: ${books.length} | Already archived: ${Object.keys(state.books).length} | Pending: ${pending.length} | Concurrency: ${opts.concurrency}`
  );

  const t0 = Date.now();
  let nextIdx = 0;
  let completedThisRun = 0;
  let okThisRun = 0;
  let failThisRun = 0;

  async function worker() {
    while (true) {
      const i = nextIdx++;
      if (i >= pending.length) return;
      const b = pending[i];
      const noKey = String(b.catalog_no);
      const folderId = state.category_folders[b.category_en];
      const fname = safeFilename(b);

      const res = await runGdrive(['mutate', 'cp', b.drive_id, fname, '--parent', folderId]);
      completedThisRun++;
      if (res.ok) {
        const newId = extractId(res.stdout);
        if (newId) {
          state.books[noKey] = newId;
          delete state.failed[noKey];
          okThisRun++;
        } else {
          state.failed[noKey] = `No ID parsed: ${res.stdout}`;
          failThisRun++;
        }
      } else {
        state.failed[noKey] = res.error;
        failThisRun++;
      }

      if (completedThisRun % 25 === 0 || completedThisRun === pending.length) {
        saveState();
        const secs = (Date.now() - t0) / 1000;
        const rate = completedThisRun / Math.max(secs, 0.1);
        const etaMin = ((pending.length - completedThisRun) / Math.max(rate, 0.01)) / 60;
        console.log(
          `  [${Object.keys(state.books).length}/${books.length}] run=${completedThisRun}/${pending.length} ok=${okThisRun} fail=${failThisRun} (${rate.toFixed(1)}/s, ETA ~${etaMin.toFixed(1)}m)`
        );
      }
    }
  }

  await Promise.all(Array.from({ length: opts.concurrency }, () => worker()));
  saveState();
  const totalSecs = ((Date.now() - t0) / 1000).toFixed(1);
  console.log(
    `\nArchive complete in ${totalSecs}s: ${Object.keys(state.books).length}/${books.length} archived, ${Object.keys(state.failed).length} failed.`
  );
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
