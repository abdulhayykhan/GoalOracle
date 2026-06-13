# 🖥️ GoalOracle Frontend

![Next.js](https://img.shields.io/badge/Next.js-14.2.35-000000?style=for-the-badge&logo=nextdotjs&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.0%2B-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4.1-38B2AC?style=for-the-badge&logo=tailwindcss&logoColor=white)
![Recharts](https://img.shields.io/badge/Recharts-3.8.1-22B5BF?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

The GoalOracle frontend is a **Next.js 14 App Router** application that renders live World Cup 2026 prediction data from the GoalOracle FastAPI backend. It features a dark/light football-themed design system, Recharts data visualizations, 5-minute ISR (Incremental Static Regeneration) on all key pages, and a persistent day/night theme toggle with zero flash on page load.

---

## 🌟 Overview

The frontend communicates exclusively with the GoalOracle FastAPI backend via the 8 typed functions in [`lib/api.ts`](lib/api.ts). Pages use Next.js `fetch()` with `{ next: { revalidate: 300 } }` for ISR — cached responses are served instantly while the backend update cycle runs in the background. Team detail pages use `{ cache: "no-store" }` for always-fresh per-team data.

The design system is built on hardcoded Tailwind hex arbitrary values (`bg-[#111827]`, `text-[#10b981]`, etc.) with CSS variable overrides in `globals.css` for the light mode theme. All custom hex classes are safelisted in `tailwind.config.ts` to prevent purging.

---

## 📄 Pages

| Route | File | Data Source | Description |
|-------|------|------------|-------------|
| `/` | `app/page.tsx` | `getDashboard()` + `getTeams(true)` | Homepage: hero card with top contender, stat summary, top 10 win probability bar chart, full WC team grid sorted by Elo |
| `/predictions` | `app/predictions/page.tsx` | `getPredictions()` | All 48 teams with win/final/sf/qf/r16/r32 probability bars — sorted descending by win probability |
| `/third-place` | `app/third-place/page.tsx` | `getThirdPlace()` | Live leaderboard of all 12 group 3rd-place teams ranked by points/GD/GF, qualifying cutoff marked at 8th position |
| `/matches` | `app/matches/page.tsx` | `getMatches()` | Paginated match history: home vs. away, scoreline, stage, Elo before/after for both teams |
| `/team/[id]` | `app/team/[id]/page.tsx` | `getTeam(id)` + `getPredictionHistory(id)` | Individual team page: current Elo, elimination status, all 6 probability fields, `EloCharts` probability timeline |
| `/wc` | `app/wc/page.tsx` | `getTeams(true)` | WC 2026 groups: standings table for groups A–L, filtered to 48 official WC teams |
| `/all-teams` | `app/all-teams/page.tsx` | `getTeams()` | All 336 teams from historical dataset, sorted by Elo, searchable via `TeamTable` component |

---

## 🧩 Components

Every component is in the [`components/`](components/) directory.

### `Navbar.tsx`
Top navigation bar present on every page. Contains:
- **Logo**: Football SVG icon (inline from `public/favicon.svg` path) + "GoalOracle" wordmark
- **Navigation links**: Home · Predictions · 3rd Place · Matches · WC 2026 · All Teams
- **Theme toggle**: `ThemeToggle` pill button on the right side

Styled with `bg-[#0d1117]` (dark) / `bg-[#064e3b]` (light — deep forest green) via the CSS theme override system.

### `TeamCard.tsx`
Summary card for a single WC team. Displays:
- Team name and 3-char code
- Current Elo rating
- Win probability percentage (if prediction data available)
- Group assignment (A–L)
- Elimination status (visual dimming if `is_eliminated`)

Used in the homepage grid and WC page.

### `TeamTable.tsx`
Full sortable, searchable team table. Columns: rank, name, Elo rating, group, elimination status. Features client-side text search filtering. Used on `/all-teams` page. Implemented with standard `<table>` HTML — no external table library.

### `ProbabilityChart.tsx`
Recharts `BarChart` displaying per-team win probabilities. Shows the top N teams as horizontal bars sorted descending by `win_probability`. Color-coded by probability range using Recharts `Cell` component.

Used on the `/predictions` page for the main predictions view.

### `EloCharts.tsx`
Recharts `LineChart` rendering the Elo rating / win probability history for an individual team over time. X-axis: `snapshot_at` timestamps. Y-axis: probability percentage. Used on `/team/[id]` for the probability timeline visualization.

### `ThemeProvider.tsx`
React context provider that:
1. Reads `localStorage.getItem("theme")` on mount
2. Sets `data-theme="dark"` or `data-theme="light"` on the `<html>` element
3. Exposes `{ theme, toggleTheme }` via `useTheme()` hook

Wrapped around the entire app in `app/layout.tsx`.

### `ThemeToggle.tsx`
Pill button consumed by `Navbar.tsx`. Reads from `useTheme()` context and calls `toggleTheme()` on click. Shows:
- 🌙 **Night** when in dark mode
- 🌤️ **Day** when in light mode

---

## 🔌 API Integration — `lib/api.ts`

All data fetching is centralized in [`lib/api.ts`](lib/api.ts). The base URL is read from `process.env.NEXT_PUBLIC_API_URL` with a fallback to `http://127.0.0.1:8000`.

```typescript
export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
```

### Available Functions

| Function | Endpoint | Cache Strategy | Returns |
|----------|---------|----------------|---------|
| `getTeams(wcOnly?: boolean)` | `GET /api/teams` | `revalidate: 300` | Array of team objects |
| `getDashboard()` | `GET /api/bracket/dashboard` | `revalidate: 300` | Top contender + stats + top10 |
| `getTeam(id: string)` | `GET /api/teams/{id}` | `no-store` | Single team + probabilities |
| `getPredictions()` | `GET /api/predictions/current` | `revalidate: 300` | All team prediction snapshots |
| `getPredictionHistory(id: string)` | `GET /api/predictions/history/{id}` | `no-store` | Time-series probability array |
| `getMatches()` | `GET /api/matches` | `revalidate: 300` | Array of match result objects |
| `getBracket()` | `GET /api/bracket` | `revalidate: 300` | All teams with Elo ratings |
| `getThirdPlace()` | `GET /api/third-place` | `revalidate: 300` | 12 third-place standings |

**Usage example:**

```typescript
// In a page component (Server Component)
import { getTeams } from "@/lib/api";

export default async function AllTeamsPage() {
  const teams = await getTeams(false); // all 336 teams
  return <TeamTable teams={teams} />;
}
```

---

## 🎨 Color Palette

The design system uses hardcoded Tailwind hex arbitrary values as the source of truth. The light mode theme overrides them via `globals.css` CSS selectors.

### Dark Mode (Default — "Night")

| Token | Hex | Usage |
|-------|-----|-------|
| Background | `#0a0a0a` | Page body background |
| Surface / Cards | `#111827` | Card backgrounds, table rows |
| Navbar | `#0d1117` | Navigation bar background |
| Border | `#1f2937` | Card borders, dividers |
| Accent / Emerald | `#10b981` | Primary accent, links, badges |
| Amber | `#f59e0b` | Warning states, highlights |
| Text Primary | `#f9fafb` | Headings, body text |
| Text Muted | `#9ca3af` | Labels, captions, secondary text |

### Light Mode ("Day" / Pitch Theme)

| Element | Dark Hex | Light Override |
|---------|---------|----------------|
| Body background | `#0a0a0a` | `#f0f9f4` (light grass tint) |
| Cards | `#111827` | `#ffffff` (clean white) |
| Navbar | `#0d1117` | `#064e3b` (deep forest green) |
| Borders | `#1f2937` | `#d1fae5` (mint green) |
| Accent | `#10b981` | `#059669` (darker emerald) |
| Text primary | `#f9fafb` | `#0d1117` (near black) |

Light mode overrides are applied via CSS selectors in `globals.css`:
```css
[data-theme="light"] body {
  background-color: #f0f9f4;
  color: #0d1117;
}
[data-theme="light"] .bg-\[\#111827\] {
  background-color: #ffffff !important;
}
```

The `<html data-theme="">` attribute is set by an inline `<script>` in `app/layout.tsx` before React hydrates, preventing any white flash on reload.

### Typography

- **Font family**: `Inter` (loaded from `@next/font/google`)
- **Heading sizes**: `text-4xl` / `text-2xl` / `text-xl` / `text-lg`
- **Body**: `text-sm` for labels and table content

---

## 🚀 Setup and Development

### Prerequisites

- Node.js 18+
- npm 9+
- GoalOracle backend running at `http://127.0.0.1:8000`

### Install dependencies

```bash
cd frontend
npm install
```

### Configure environment

```bash
cp .env.example .env.local
```

Edit `frontend/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

### Start development server

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

The Next.js dev server supports hot module replacement — all component changes reflect instantly. API calls use `no-store` or `revalidate: 300` depending on the page; in dev mode, `no-store` fetches hit the backend live.

### Linting

```bash
npm run lint
```

ESLint is configured with `eslint-config-next` — catches Next.js-specific anti-patterns including misuse of `<img>` vs `<Image />`, missing `key` props, and hook rule violations.

### Type checking

```bash
npx tsc --noEmit
```

The project uses TypeScript strict mode (`"strict": true` in `tsconfig.json`).

---

## 🏗️ Build

### Production build

```bash
npm run build
```

Output summary shows route types (static, ISR, dynamic) and bundle sizes. All pages with `revalidate: 300` show as ISR routes. Expected build time: ~30 seconds.

### Start production server locally

```bash
npm run start
```

Serves the production build on port 3000.

---

## ☁️ Deploying to Vercel

### Option A — Vercel CLI

```bash
# Install Vercel CLI
npm install -g vercel

# Deploy to Vercel
cd frontend
vercel deploy --prod
```

### Option B — GitHub Integration

1. Push the repository to GitHub
2. Connect the repository at [vercel.com/new](https://vercel.com/new)
3. Set **Root Directory** to `frontend/`
4. Vercel auto-detects Next.js — no build configuration needed

### Environment Variables (Vercel Dashboard)

In **Settings → Environment Variables**, add:

| Key | Value |
|-----|-------|
| `NEXT_PUBLIC_API_URL` | `https://goaloracle-api-xxxx.run.app` |

Redeploy after setting the variable for it to take effect.

---

## 🔐 Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `NEXT_PUBLIC_API_URL` | ✅ | `http://127.0.0.1:8000` | Base URL for all backend API calls. No trailing slash. In production, set to the Cloud Run service URL |

---

## 📄 License

This project is open-source and available for educational and commercial use under the MIT License.

---

**Made with ❤️ by [Abdul Hayy Khan](https://www.linkedin.com/in/abdulhayykhan/)**
