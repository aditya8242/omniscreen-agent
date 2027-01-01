# OmniScreen Reality Hub - Obsidian Instrument Desktop Dashboard
# Designed strictly to Obsidian Instrument & Apple Human Interface Guidelines standards (zero emojis)

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>OmniScreen Reality Hub</title>
  <link rel="icon" type="image/svg+xml" href="/favicon.svg">
  <style>
    :root {
      --bg: #000000;
      --card-bg: rgba(20, 20, 23, 0.94);
      --card-secondary: rgba(28, 28, 32, 0.92);
      --card-border: rgba(255, 255, 255, 0.08);
      --card-border-hover: rgba(255, 255, 255, 0.16);
      --card-highlight: inset 0 1px 0 0 rgba(255, 255, 255, 0.12);
      --card-shadow: 0 12px 36px rgba(0, 0, 0, 0.55), inset 0 1px 0 0 rgba(255, 255, 255, 0.10);
      --card-shadow-hover: 0 16px 44px rgba(0, 0, 0, 0.7), inset 0 1px 0 0 rgba(255, 255, 255, 0.16);
      --text-main: #FFFFFF;
      --text-secondary: #8E8E93;
      --text-muted: #636366;
      --blue: #0A84FF;
      --blue-hover: #0071E3;
      --blue-glow: rgba(10, 132, 255, 0.28);
      --green: #30D158;
      --green-glow: rgba(48, 209, 88, 0.25);
      --orange: #FF9F0A;
      --orange-glow: rgba(255, 159, 10, 0.25);
      --purple: #BF5AF2;
      --purple-glow: rgba(191, 90, 242, 0.25);
      --red: #FF453A;
      --font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "SF Pro Text", "Inter", "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      --font-mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;
      --ease-spring: cubic-bezier(0.16, 1, 0.3, 1);
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
      -webkit-font-smoothing: antialiased;
    }

    body {
      background-color: var(--bg);
      background-image:
        radial-gradient(ellipse 480px 260px at 50% 0%, rgba(10, 132, 255, 0.09) 0%, transparent 80%),
        radial-gradient(ellipse 360px 180px at 50% 180px, rgba(191, 90, 242, 0.04) 0%, transparent 80%);
      background-repeat: no-repeat;
      color: var(--text-main);
      font-family: var(--font-family);
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding: 24px 16px 40px;
      user-select: none;
      overflow-x: hidden;
    }

    .container {
      width: 100%;
      max-width: 500px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    /* Tabular Numerals Utility */
    .tabular-num {
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    /* Navigation Bar */
    .nav-bar {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 0 4px 6px;
    }

    .nav-brand {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .nav-actions {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    .brand-icon {
      width: 32px;
      height: 32px;
      border-radius: 9px;
      overflow: hidden;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 2px 12px rgba(10, 132, 255, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.2);
    }

    .nav-title {
      font-size: 19px;
      font-weight: 700;
      letter-spacing: -0.4px;
      white-space: nowrap;
    }

    .live-status-pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      background: rgba(48, 209, 88, 0.12);
      border: 1px solid rgba(48, 209, 88, 0.28);
      color: var(--green);
      font-size: 11px;
      font-weight: 600;
      padding: 5px 11px;
      border-radius: 999px;
      letter-spacing: 0.2px;
      white-space: nowrap;
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
      transition: all 0.2s ease;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    .live-status-pill.offline {
      background: rgba(255, 69, 58, 0.14);
      border-color: rgba(255, 69, 58, 0.35);
      color: var(--red);
    }

    .pulse-dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: var(--green);
      box-shadow: 0 0 8px var(--green);
      animation: pulse 2s infinite ease-in-out;
    }

    .live-status-pill.offline .pulse-dot {
      background: var(--red);
      box-shadow: 0 0 8px var(--red);
      animation: none;
    }

    @keyframes pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.35; transform: scale(0.85); }
    }

    /* Cards */
    .card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 20px;
      padding: 20px;
      box-shadow: var(--card-shadow);
      position: relative;
    }

    .card-header-label {
      font-size: 11px;
      font-weight: 700;
      color: var(--text-muted);
      letter-spacing: 0.8px;
      text-transform: uppercase;
      margin-bottom: 6px;
    }

    /* Hero Gauge Card */
    .hero-card {
      text-align: center;
      padding: 26px 20px 24px;
      display: flex;
      flex-direction: column;
      align-items: center;
      overflow: hidden;
    }

    .hero-dial-wrap {
      position: relative;
      width: 180px;
      height: 180px;
      margin: 10px auto 14px;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .hero-dial-svg {
      transform: rotate(-90deg);
      width: 180px;
      height: 180px;
      filter: drop-shadow(0 0 16px rgba(10, 132, 255, 0.24));
    }

    .hero-dial-bg {
      fill: none;
      stroke: rgba(255, 255, 255, 0.05);
      stroke-width: 14;
    }

    .hero-dial-fill {
      fill: none;
      stroke: url(#heroGradient);
      stroke-width: 14;
      stroke-linecap: round;
      stroke-dasharray: 452;
      stroke-dashoffset: 452;
      transition: stroke-dashoffset 0.9s var(--ease-spring);
    }

    .hero-time-center {
      position: absolute;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      text-align: center;
    }

    .hero-time-val {
      font-size: 38px;
      font-weight: 800;
      letter-spacing: -1.2px;
      line-height: 1;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
      color: #FFFFFF;
      text-shadow: 0 0 24px rgba(255, 255, 255, 0.16);
    }

    .hero-sub-text {
      font-size: 12px;
      color: var(--text-secondary);
      margin-top: 4px;
    }

    .hero-pill-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: center;
      gap: 8px;
      margin-top: 10px;
    }

    .hero-goal-pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 11px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid rgba(255, 255, 255, 0.10);
      color: var(--text-secondary);
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
      font-family: inherit;
      font-variant-numeric: tabular-nums;
      transition: background 0.15s, border-color 0.15s, color 0.15s;
    }

    .hero-goal-pill.widget-active {
      color: #30D158;
      border-color: rgba(48, 209, 88, 0.35);
      background: rgba(48, 209, 88, 0.10);
    }

    .hero-goal-pill:hover {
      background: rgba(255, 255, 255, 0.10);
      border-color: rgba(255, 255, 255, 0.20);
      color: #FFFFFF;
    }

    .hero-goal-pill.over-goal {
      color: var(--orange);
      border-color: rgba(255, 159, 10, 0.35);
      background: rgba(255, 159, 10, 0.10);
    }

    .settings-field-label {
      font-size: 12px;
      font-weight: 600;
      color: var(--text-secondary);
      margin-bottom: 4px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .settings-field-hint {
      font-size: 11px;
      color: var(--text-muted);
      font-weight: 500;
    }

    /* 2-Column Metric Strip */
    .metric-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }

    .metric-box {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 18px;
      padding: 16px 18px;
      box-shadow: var(--card-shadow);
      transition: border-color 0.2s ease, transform 0.2s var(--ease-spring);
    }

    .metric-box:hover {
      border-color: var(--card-border-hover);
      transform: translateY(-1px);
    }

    .metric-box-title {
      font-size: 10.5px;
      font-weight: 700;
      color: var(--text-muted);
      letter-spacing: 0.8px;
      text-transform: uppercase;
      margin-bottom: 6px;
    }

    .metric-box-value {
      font-size: 24px;
      font-weight: 700;
      letter-spacing: -0.6px;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    .text-orange { color: var(--orange); }
    .text-purple { color: var(--purple); }
    .text-blue { color: var(--blue); }
    .text-green { color: var(--green); }

    /* Cognitive Attention / SSI Strip */
    .ssi-card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 18px;
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      box-shadow: var(--card-shadow);
    }

    .ssi-top-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }

    .ssi-label {
      font-size: 11px;
      font-weight: 700;
      color: var(--text-muted);
      letter-spacing: 0.6px;
      text-transform: uppercase;
    }

    .ssi-badge {
      font-size: 11px;
      font-weight: 700;
      padding: 4px 11px;
      border-radius: 999px;
      letter-spacing: 0.2px;
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
      border: 1px solid currentColor;
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
    }

    .ssi-desc {
      font-size: 12px;
      color: var(--text-secondary);
      line-height: 1.45;
    }

    /* Focus Score & App Categorization Card */
    .focus-card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 18px;
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 11px;
      box-shadow: var(--card-shadow);
    }

    .focus-bar-track {
      height: 8px;
      width: 100%;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.06);
      overflow: hidden;
      display: flex;
      gap: 2px;
    }

    .focus-bar-seg {
      height: 100%;
      min-width: 3px;
      transition: width 0.35s var(--ease-spring);
    }

    .focus-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 8px 12px;
    }

    .focus-cat-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 12px;
      color: var(--text-secondary);
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    .focus-cat-name {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-weight: 600;
      color: var(--text-primary);
    }

    .focus-cat-dot {
      width: 8px;
      height: 8px;
      border-radius: 999px;
      flex-shrink: 0;
    }

    .focus-apps-wrap {
      border-top: 1px solid rgba(255, 255, 255, 0.07);
      padding-top: 10px;
      display: flex;
      flex-direction: column;
      gap: 7px;
    }

    .focus-apps-caption {
      font-size: 11px;
      color: var(--text-muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .focus-apps-list {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }

    .focus-app-chip {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid rgba(255, 255, 255, 0.10);
      color: var(--text-primary);
      border-radius: 999px;
      padding: 4px 9px;
      font-size: 11px;
      font-weight: 500;
      cursor: pointer;
      font-family: inherit;
      transition: background 0.15s, border-color 0.15s;
    }

    .focus-app-chip:hover {
      background: rgba(255, 255, 255, 0.12);
      border-color: rgba(255, 255, 255, 0.24);
    }

    .focus-app-chip-tag {
      color: var(--text-muted);
      font-size: 10px;
      font-weight: 600;
    }

    .app-pill-btn {
      cursor: pointer;
      transition: border-color 0.15s, background 0.15s;
    }

    .app-pill-btn:hover {
      border-color: rgba(255, 255, 255, 0.26);
      background: rgba(255, 255, 255, 0.10);
    }

    .cat-choice-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin: 4px 0 12px;
    }

    .cat-choice-btn {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 10px 12px;
      border-radius: 12px;
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid rgba(255, 255, 255, 0.12);
      color: #FFFFFF;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      font-family: inherit;
      transition: background 0.15s, border-color 0.15s;
    }

    .cat-choice-btn:hover {
      background: rgba(255, 255, 255, 0.12);
    }

    .cat-choice-btn.active {
      border-color: var(--blue);
      background: rgba(10, 132, 255, 0.16);
    }

    /* Unified Cross-Device App Leaderboard Card */
    .leaderboard-card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 18px;
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 11px;
      box-shadow: var(--card-shadow);
    }

    /* Weekly Report Card */
    .weekly-card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 18px;
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      box-shadow: var(--card-shadow);
    }

    .weekly-headline {
      font-size: 14px;
      font-weight: 700;
      color: var(--text-primary);
      letter-spacing: -0.01em;
    }

    .weekly-metrics-grid {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 8px;
    }

    .weekly-stat-pill {
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid rgba(255, 255, 255, 0.07);
      border-radius: 12px;
      padding: 9px 10px;
    }

    .weekly-stat-label {
      font-size: 10px;
      font-weight: 600;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      color: var(--text-muted);
    }

    .weekly-stat-val {
      font-size: 14px;
      font-weight: 700;
      color: var(--text-primary);
      margin-top: 2px;
      font-variant-numeric: tabular-nums;
    }

    .weekly-foot {
      font-size: 11.5px;
      color: var(--text-secondary);
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 6px;
    }

    .settings-toggle-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 10px 12px;
      border-radius: 12px;
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid rgba(255, 255, 255, 0.08);
      margin: 6px 0 12px;
      font-size: 12.5px;
      color: var(--text-primary);
    }

    .leaderboard-controls {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-wrap: wrap;
    }

    .leaderboard-search {
      flex: 1 1 150px;
      min-width: 0;
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid rgba(255, 255, 255, 0.12);
      border-radius: 10px;
      padding: 7px 10px;
      font-size: 12px;
      color: var(--text-main);
      font-family: inherit;
      outline: none;
      transition: border-color 0.15s;
    }

    .leaderboard-search:focus {
      border-color: var(--blue);
    }

    .leaderboard-search::placeholder {
      color: var(--text-muted);
    }

    .leaderboard-device-pills {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      align-items: center;
    }

    .leaderboard-dev-pill {
      appearance: none;
      border: 1px solid rgba(255, 255, 255, 0.12);
      background: rgba(255, 255, 255, 0.05);
      color: var(--text-secondary);
      border-radius: 999px;
      padding: 5px 11px;
      font-size: 11px;
      font-weight: 600;
      font-family: inherit;
      cursor: pointer;
      white-space: nowrap;
      transition: background 0.15s, border-color 0.15s, color 0.15s;
    }

    .leaderboard-dev-pill:hover {
      border-color: rgba(255, 255, 255, 0.24);
      color: var(--text-main);
    }

    .leaderboard-dev-pill.active {
      background: rgba(10, 132, 255, 0.18);
      border-color: rgba(10, 132, 255, 0.55);
      color: var(--blue);
    }

    .leaderboard-list {
      display: flex;
      flex-direction: column;
      gap: 9px;
    }

    .leaderboard-row {
      display: flex;
      flex-direction: column;
      gap: 5px;
      padding: 8px 10px;
      border-radius: 12px;
      background: rgba(255, 255, 255, 0.03);
      border: 1px solid rgba(255, 255, 255, 0.06);
    }

    .leaderboard-row-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }

    .leaderboard-app-left {
      display: flex;
      align-items: center;
      gap: 7px;
      min-width: 0;
    }

    .leaderboard-rank {
      font-size: 11px;
      font-weight: 700;
      color: var(--text-muted);
      min-width: 20px;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    .leaderboard-app-btn {
      background: none;
      border: none;
      padding: 0;
      color: var(--text-primary);
      font-size: 13px;
      font-weight: 600;
      font-family: inherit;
      cursor: pointer;
      text-align: left;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .leaderboard-app-btn:hover {
      color: var(--blue);
    }

    .leaderboard-cat-tag {
      font-size: 10px;
      font-weight: 600;
      padding: 2px 7px;
      border-radius: 999px;
      flex-shrink: 0;
    }

    .leaderboard-metrics {
      font-size: 12px;
      font-weight: 600;
      color: var(--text-primary);
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    .leaderboard-share {
      color: var(--text-muted);
      font-weight: 500;
      margin-left: 4px;
    }

    .leaderboard-bar-track {
      height: 5px;
      width: 100%;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.06);
      overflow: hidden;
    }

    .leaderboard-bar-fill {
      height: 100%;
      border-radius: 999px;
      transition: width 0.35s var(--ease-spring);
    }

    .leaderboard-devices {
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
    }

    .leaderboard-dev-badge {
      font-size: 10px;
      color: var(--text-secondary);
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid rgba(255, 255, 255, 0.08);
      border-radius: 999px;
      padding: 2px 7px;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    .leaderboard-expand-btn {
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid rgba(255, 255, 255, 0.10);
      color: var(--text-secondary);
      border-radius: 10px;
      padding: 7px 12px;
      font-size: 12px;
      font-weight: 600;
      font-family: inherit;
      cursor: pointer;
      transition: background 0.15s, color 0.15s;
    }

    .leaderboard-expand-btn:hover {
      background: rgba(255, 255, 255, 0.10);
      color: var(--text-primary);
    }

    /* Section Headers */
    .section-title-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 4px;
      padding: 0 4px;
    }

    .section-title {
      font-size: 11px;
      font-weight: 700;
      color: var(--text-muted);
      letter-spacing: 0.8px;
      text-transform: uppercase;
    }

    .section-actions {
      display: flex;
      align-items: center;
      gap: 14px;
    }

    .text-action-link {
      font-size: 12px;
      color: var(--blue);
      text-decoration: none;
      font-weight: 600;
      cursor: pointer;
      transition: color 0.15s ease;
    }

    .text-action-link:hover {
      color: #38A2FF;
      text-decoration: underline;
    }

    /* Device Fleet List */
    .device-list {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .device-row {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 16px;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      box-shadow: var(--card-shadow);
      transition: background 0.2s ease, border-color 0.2s ease, transform 0.2s var(--ease-spring), box-shadow 0.2s var(--ease-spring);
    }

    .device-row:hover {
      background: rgba(26, 26, 32, 0.85);
      border-color: var(--card-border-hover);
      transform: translateY(-1.5px);
      box-shadow: var(--card-shadow-hover);
    }

    .device-top-line {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .device-name-wrap {
      display: flex;
      align-items: center;
      gap: 11px;
    }

    .device-icon-badge {
      width: 36px;
      height: 36px;
      border-radius: 10px;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      border: 1px solid rgba(255, 255, 255, 0.08);
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12);
    }

    .badge-pc { background: rgba(10, 132, 255, 0.15); color: var(--blue); }
    .badge-phone { background: rgba(191, 90, 242, 0.15); color: var(--purple); }
    .badge-tv { background: rgba(255, 159, 10, 0.15); color: var(--orange); }

    .device-name {
      font-size: 15px;
      font-weight: 600;
      letter-spacing: -0.2px;
    }

    .device-duration {
      font-size: 16px;
      font-weight: 700;
      letter-spacing: -0.3px;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    .device-apps-pills {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 2px;
    }

    .app-pill {
      background: rgba(255, 255, 255, 0.05);
      border: 1px solid rgba(255, 255, 255, 0.06);
      padding: 3px 9px;
      border-radius: 7px;
      font-size: 11px;
      color: var(--text-secondary);
      font-weight: 500;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    .device-meta-actions {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 11px;
      color: var(--text-muted);
      margin-top: 4px;
      padding-top: 8px;
      border-top: 1px solid rgba(255, 255, 255, 0.06);
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    .btn-meta {
      background: rgba(255, 255, 255, 0.04);
      border: 1px solid rgba(255, 255, 255, 0.06);
      color: var(--text-secondary);
      font-size: 11px;
      font-weight: 600;
      cursor: pointer;
      padding: 4px 10px;
      border-radius: 7px;
      font-family: inherit;
      transition: background 0.15s, color 0.15s, border-color 0.15s;
    }

    .btn-meta:hover {
      color: var(--text-main);
      background: rgba(255, 255, 255, 0.10);
      border-color: rgba(255, 255, 255, 0.14);
    }

    .btn-meta.btn-danger:hover {
      color: var(--red);
      background: rgba(255, 69, 58, 0.14);
      border-color: rgba(255, 69, 58, 0.3);
    }

    /* Smart TV Card */
    .tv-card {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .tv-status-badge {
      font-size: 11px;
      font-weight: 600;
      padding: 4px 9px;
      border-radius: 7px;
      white-space: nowrap;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
      border: 1px solid transparent;
    }
    .tv-online {
      background: rgba(48, 209, 88, 0.15);
      border-color: rgba(48, 209, 88, 0.3);
      color: var(--green);
    }
    .tv-offline {
      background: rgba(255, 255, 255, 0.05);
      border-color: rgba(255, 255, 255, 0.08);
      color: var(--text-muted);
    }

    /* Primary Action Button */
    .btn-primary {
      background: linear-gradient(180deg, #0A84FF 0%, #0071E3 100%);
      color: #FFFFFF;
      border: 1px solid rgba(255, 255, 255, 0.18);
      border-radius: 14px;
      padding: 15px 20px;
      font-size: 15px;
      font-weight: 600;
      letter-spacing: -0.2px;
      width: 100%;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 9px;
      font-family: inherit;
      box-shadow: 0 4px 18px rgba(10, 132, 255, 0.35), inset 0 1px 0 0 rgba(255, 255, 255, 0.25);
      transition: all 0.2s var(--ease-spring);
    }

    .btn-primary:hover {
      background: linear-gradient(180deg, #1C8DFF 0%, #007AFF 100%);
      box-shadow: 0 6px 24px rgba(10, 132, 255, 0.45), inset 0 1px 0 0 rgba(255, 255, 255, 0.35);
      transform: translateY(-1px);
    }

    .btn-primary:active {
      transform: scale(0.985);
      box-shadow: 0 2px 10px rgba(10, 132, 255, 0.25);
    }

    /* In-UI Glassmorphic Modal Dialog */
    .modal-overlay {
      position: fixed;
      top: 0;
      left: 0;
      right: 0;
      bottom: 0;
      background: rgba(0, 0, 0, 0.72);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 1000;
      padding: 20px;
      animation: modalFadeIn 0.2s var(--ease-spring);
    }

    @keyframes modalFadeIn {
      from { opacity: 0; }
      to { opacity: 1; }
    }

    .modal-box {
      background: #141418;
      border: 1px solid rgba(255, 255, 255, 0.12);
      border-radius: 22px;
      width: 100%;
      max-width: 380px;
      padding: 24px 22px 20px;
      display: flex;
      flex-direction: column;
      gap: 14px;
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.8), inset 0 1px 0 0 rgba(255, 255, 255, 0.14);
      animation: modalScaleUp 0.22s var(--ease-spring);
    }

    @keyframes modalScaleUp {
      from { transform: scale(0.95); opacity: 0; }
      to { transform: scale(1); opacity: 1; }
    }

    .modal-title {
      font-size: 17px;
      font-weight: 700;
      letter-spacing: -0.3px;
      text-align: center;
    }

    .modal-desc {
      font-size: 13px;
      color: var(--text-secondary);
      text-align: center;
      line-height: 1.45;
    }

    .modal-input {
      background: #1C1C22;
      border: 1px solid rgba(255, 255, 255, 0.12);
      border-radius: 12px;
      padding: 12px 14px;
      color: #FFFFFF;
      font-size: 14px;
      font-family: inherit;
      outline: none;
      width: 100%;
      box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.4);
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }

    .modal-input:focus {
      border-color: var(--blue);
      box-shadow: 0 0 0 3px rgba(10, 132, 255, 0.2), inset 0 1px 2px rgba(0, 0, 0, 0.4);
    }

    .modal-actions {
      display: flex;
      gap: 10px;
      margin-top: 4px;
    }

    .modal-btn {
      flex: 1;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      text-decoration: none;
      border: 1px solid transparent;
      border-radius: 12px;
      padding: 12px;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      font-family: inherit;
      transition: background 0.15s, transform 0.05s;
    }

    .modal-btn-cancel {
      background: #24242A;
      border-color: rgba(255, 255, 255, 0.08);
      color: #FFFFFF;
    }
    .modal-btn-cancel:hover {
      background: #32323A;
    }

    .modal-btn-danger {
      background: var(--red);
      color: #FFFFFF;
      box-shadow: 0 2px 12px rgba(255, 69, 58, 0.3), inset 0 1px 0 rgba(255, 255, 255, 0.2);
    }
    .modal-btn-danger:hover {
      background: #E0352A;
    }

    .modal-btn-primary {
      background: linear-gradient(180deg, #0A84FF 0%, #0071E3 100%);
      color: #FFFFFF;
      border-color: rgba(255, 255, 255, 0.18);
      box-shadow: 0 2px 12px rgba(10, 132, 255, 0.35), inset 0 1px 0 rgba(255, 255, 255, 0.2);
    }
    .modal-btn-primary:hover {
      background: linear-gradient(180deg, #1C8DFF 0%, #007AFF 100%);
    }

    /* QR Code Display in Modal */
    .qr-container {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 12px;
    }

    .qr-image-frame {
      background: #FFFFFF;
      padding: 12px;
      border-radius: 18px;
      width: 186px;
      height: 186px;
      display: flex;
      align-items: center;
      justify-content: center;
      color: #1C1C1E;
      font-size: 12px;
      text-align: center;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.4);
    }

    .qr-image-frame img {
      width: 162px;
      height: 162px;
      display: block;
    }

    .qr-address-badge {
      font-family: var(--font-mono);
      font-size: 13px;
      color: var(--green);
      background: rgba(48, 209, 88, 0.1);
      border: 1px solid rgba(48, 209, 88, 0.28);
      padding: 6px 14px;
      border-radius: 8px;
      user-select: all;
      font-variant-numeric: tabular-nums;
      font-feature-settings: "tnum" 1;
    }

    /* Pill Toast Notification */
    .toast-pill {
      position: fixed;
      bottom: 24px;
      background: rgba(22, 22, 26, 0.94);
      border: 1px solid rgba(255, 255, 255, 0.15);
      color: #FFFFFF;
      font-size: 13px;
      font-weight: 500;
      padding: 10px 18px;
      border-radius: 999px;
      box-shadow: 0 12px 36px rgba(0, 0, 0, 0.7), inset 0 1px 0 0 rgba(255, 255, 255, 0.12);
      backdrop-filter: blur(24px);
      -webkit-backdrop-filter: blur(24px);
      display: flex;
      align-items: center;
      gap: 8px;
      z-index: 2000;
      opacity: 0;
      transform: translateY(20px);
      pointer-events: none;
      transition: opacity 0.25s var(--ease-spring), transform 0.25s var(--ease-spring);
    }

    .toast-pill.visible {
      opacity: 1;
      transform: translateY(0);
    }

    .nav-btn-share {
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.14);
      color: #FFFFFF;
      padding: 5px 12px;
      border-radius: 980px;
      font-size: 12px;
      font-weight: 600;
      white-space: nowrap;
      cursor: pointer;
      font-family: inherit;
      transition: background 0.15s, border-color 0.15s;
    }
    .nav-btn-share:hover {
      background: rgba(255, 255, 255, 0.14);
      border-color: rgba(255, 255, 255, 0.24);
    }

    /* Wrap through 489px: a single row clips the status pill on wider phones, including 428-430px. */
    @media (max-width: 489px) {
      .nav-bar {
        flex-wrap: wrap;
        align-items: center;
        gap: 8px;
      }
      .nav-brand {
        min-width: 0;
      }
      .nav-title {
        font-size: 16px;
      }
      .nav-actions {
        width: 100%;
        justify-content: flex-end;
        flex-wrap: wrap;
        gap: 6px;
      }
      .nav-btn-share {
        padding: 5px 10px;
      }
      .live-status-pill {
        padding: 5px 9px;
      }
    }

    .modal-btn-secondary {
      background: #2C2C34;
      border-color: rgba(255, 255, 255, 0.12);
      color: #FFFFFF;
    }
    .modal-btn-secondary:hover {
      background: #3A3A44;
    }

    .export-group {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .export-modal-box {
      max-height: calc(100vh - 40px);
      overflow-y: auto;
    }

    @media (max-width: 380px) {
      .export-modal-box {
        padding: 20px 16px 16px;
      }
      .export-modal-box .modal-btn {
        font-size: 13px;
        padding: 11px 8px;
      }
    }

    /* Footer */
    .footer-note {
      text-align: center;
      font-size: 11px;
      color: var(--text-muted);
      margin-top: 6px;
      line-height: 1.5;
      letter-spacing: 0.2px;
    }

    /* Multi-Day Date Switcher */
    .date-nav-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 16px;
      padding: 8px 12px;
      box-shadow: var(--card-shadow);
    }

    .date-nav-btn {
      background: rgba(255, 255, 255, 0.06);
      border: 1px solid rgba(255, 255, 255, 0.1);
      color: #FFFFFF;
      width: 32px;
      height: 32px;
      border-radius: 10px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;
      transition: background 0.15s, border-color 0.15s, opacity 0.15s;
    }

    .date-nav-btn:hover:not(:disabled) {
      background: rgba(255, 255, 255, 0.12);
      border-color: rgba(255, 255, 255, 0.2);
    }

    .date-nav-btn:disabled {
      opacity: 0.35;
      cursor: default;
    }

    .date-center-group {
      display: flex;
      align-items: center;
      gap: 8px;
      position: relative;
    }

    .date-label-btn {
      background: transparent;
      border: none;
      color: #FFFFFF;
      font-family: inherit;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      padding: 4px 10px;
      border-radius: 8px;
      font-variant-numeric: tabular-nums;
      transition: background 0.15s;
    }

    .date-label-btn:hover {
      background: rgba(255, 255, 255, 0.08);
    }

    .date-today-pill {
      display: none;
      background: rgba(10, 132, 255, 0.16);
      border: 1px solid rgba(10, 132, 255, 0.32);
      color: var(--blue);
      font-size: 11px;
      font-weight: 600;
      padding: 3px 9px;
      border-radius: 999px;
      cursor: pointer;
      font-family: inherit;
    }

    .date-today-pill:hover {
      background: rgba(10, 132, 255, 0.25);
    }

    /* 7-Day Exposure Trend Card */
    .history-card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 18px;
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      box-shadow: var(--card-shadow);
    }

    .history-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .history-meta {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 11px;
      color: var(--text-secondary);
      font-variant-numeric: tabular-nums;
    }

    .history-delta-badge {
      padding: 3px 8px;
      border-radius: 999px;
      font-size: 10.5px;
      font-weight: 700;
      background: rgba(255, 255, 255, 0.08);
      color: var(--text-secondary);
    }

    .history-bars-grid {
      display: grid;
      grid-template-columns: repeat(7, 1fr);
      gap: 8px;
      align-items: end;
      height: 118px;
      padding-top: 14px;
    }

    .history-bar-col {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 5px;
      height: 100%;
      cursor: pointer;
      border-radius: 10px;
      padding: 4px 2px;
      border: 1px solid transparent;
      transition: background 0.15s, border-color 0.15s;
    }

    .history-bar-col:hover {
      background: rgba(255, 255, 255, 0.05);
    }

    .history-bar-col.active {
      background: rgba(10, 132, 255, 0.1);
      border-color: rgba(10, 132, 255, 0.35);
    }

    .history-bar-val {
      font-size: 9.5px;
      font-weight: 600;
      color: var(--text-secondary);
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
      min-height: 12px;
    }

    .history-bar-track {
      flex: 1;
      width: 100%;
      max-width: 24px;
      background: rgba(255, 255, 255, 0.05);
      border-radius: 6px;
      display: flex;
      align-items: flex-end;
      overflow: hidden;
      position: relative;
    }

    .history-bar-fill {
      width: 100%;
      border-radius: 6px 6px 0 0;
      background: linear-gradient(180deg, #0A84FF 0%, #BF5AF2 100%);
      position: relative;
      transition: height 0.45s var(--ease-spring);
      min-height: 0;
    }

    .history-bar-overlap {
      position: absolute;
      bottom: 0;
      left: 0;
      right: 0;
      background: rgba(255, 159, 10, 0.9);
      border-radius: 0;
    }

    .history-bar-day {
      font-size: 10px;
      font-weight: 600;
      color: var(--text-muted);
    }

    .history-bar-col.active .history-bar-day {
      color: #FFFFFF;
    }

    .history-legend {
      display: flex;
      align-items: center;
      justify-content: space-between;
      font-size: 10.5px;
      color: var(--text-muted);
      border-top: 1px solid rgba(255, 255, 255, 0.06);
      padding-top: 8px;
    }

    .legend-items {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .legend-dot {
      display: inline-block;
      width: 8px;
      height: 8px;
      border-radius: 2px;
      margin-right: 4px;
      vertical-align: middle;
    }

    /* 24-Hour Cross-Device Overlap Timeline */
    .timeline-card {
      background: var(--card-bg);
      border: 1px solid var(--card-border);
      border-radius: 18px;
      padding: 16px 18px;
      display: flex;
      flex-direction: column;
      gap: 11px;
      box-shadow: var(--card-shadow);
    }

    .timeline-readout {
      font-size: 11px;
      font-weight: 600;
      color: var(--text-secondary);
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .timeline-lanes {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }

    .timeline-row {
      display: grid;
      grid-template-columns: 52px 1fr;
      align-items: center;
      gap: 10px;
    }

    .timeline-lane-label {
      font-size: 10.5px;
      font-weight: 600;
      color: var(--text-secondary);
      text-align: right;
      white-space: nowrap;
    }

    .timeline-track {
      position: relative;
      height: 16px;
      background: rgba(255, 255, 255, 0.045);
      border: 1px solid rgba(255, 255, 255, 0.06);
      border-radius: 6px;
      overflow: hidden;
    }

    .timeline-block {
      position: absolute;
      top: 1px;
      bottom: 1px;
      min-width: 2px;
      border-radius: 4px;
      cursor: pointer;
      transition: filter 0.15s ease, transform 0.15s ease;
    }

    .timeline-block:hover {
      filter: brightness(1.25);
      z-index: 3;
    }

    .lane-pc { background: rgba(10, 132, 255, 0.88); }
    .lane-mobile { background: rgba(191, 90, 242, 0.88); }
    .lane-tv { background: rgba(48, 209, 88, 0.85); }
    .lane-overlap {
      background: rgba(255, 159, 10, 0.95);
      box-shadow: 0 0 8px rgba(255, 159, 10, 0.35);
    }

    .timeline-now-marker {
      position: absolute;
      top: 0;
      bottom: 0;
      width: 1.5px;
      background: rgba(255, 255, 255, 0.45);
      z-index: 2;
      pointer-events: none;
    }

    .timeline-axis {
      display: grid;
      grid-template-columns: 52px 1fr;
      gap: 10px;
      margin-top: -2px;
    }

    .timeline-axis-ticks {
      display: flex;
      justify-content: space-between;
      font-size: 9.5px;
      color: var(--text-muted);
      font-variant-numeric: tabular-nums;
    }
  </style>
</head>
<body>

  <div class="container">

    <!-- 1. Navigation Header -->
    <div class="nav-bar">
      <div class="nav-brand">
        <div class="brand-icon" aria-hidden="true">
          <svg width="32" height="32" viewBox="0 0 512 512" xmlns="http://www.w3.org/2000/svg">
            <rect x="0" y="0" width="512" height="512" rx="120" fill="#14141A"/>
            <circle cx="204" cy="256" r="118" fill="none" stroke="#0A84FF" stroke-width="44"/>
            <circle cx="308" cy="256" r="118" fill="none" stroke="#BF5AF2" stroke-width="44"/>
            <circle cx="256" cy="256" r="28" fill="#30D158"/>
          </svg>
        </div>
        <div class="nav-title">OmniScreen Reality</div>
      </div>
      <div class="nav-actions">
        <button id="btnGoalSettings" class="nav-btn-share" onclick="openSettingsModal()" title="Daily exposure goal and alert settings">Goal</button>
        <button class="nav-btn-share" onclick="openRealityCardModal()" title="Export shareable Daily Reality Card">Share Card</button>
        <div id="hubStatusPill" class="live-status-pill">
          <span class="pulse-dot"></span>
          <span id="hubStatusText">Live Sync</span>
        </div>
      </div>
    </div>

    <!-- 1b. Multi-Day Date Switcher -->
    <div class="date-nav-bar" id="dateNavBar">
      <button class="date-nav-btn" id="btnPrevDay" onclick="shiftSelectedDate(-1)" title="Previous day (Left Arrow)" aria-label="Previous day">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="15 18 9 12 15 6"></polyline>
        </svg>
      </button>
      <div class="date-center-group">
        <button class="date-label-btn" id="dateDisplayBtn" onclick="openDatePicker()" title="Jump to date">Today</button>
        <input type="date" id="datePickerInput" onchange="onDatePickerChange(this.value)" style="position: absolute; opacity: 0; width: 0; height: 0; pointer-events: none;" tabindex="-1">
        <button class="date-today-pill" id="btnTodayJump" onclick="jumpToToday()" title="Jump to today (T)">Today</button>
      </div>
      <button class="date-nav-btn" id="btnNextDay" onclick="shiftSelectedDate(1)" title="Next day (Right Arrow)" aria-label="Next day" disabled>
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="9 18 15 12 9 6"></polyline>
        </svg>
      </button>
    </div>

    <!-- 2. Hero Screen Time Gauge -->
    <div class="card hero-card">
      <div class="card-header-label">Combined Screen Time</div>

      <div class="hero-dial-wrap">
        <svg class="hero-dial-svg" viewBox="0 0 176 176">
          <defs>
            <linearGradient id="heroGradient" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#0A84FF"/>
              <stop offset="50%" stop-color="#BF5AF2"/>
              <stop offset="100%" stop-color="#30D158"/>
            </linearGradient>
          </defs>
          <circle class="hero-dial-bg" cx="88" cy="88" r="72"/>
          <circle id="heroDialProgress" class="hero-dial-fill" cx="88" cy="88" r="72"/>
        </svg>
        <div class="hero-time-center">
          <div id="heroTime" class="hero-time-val">0m</div>
        </div>
      </div>

      <div id="heroSub" class="hero-sub-text">Combined time across active devices today</div>
      <div class="hero-pill-row">
        <button id="heroGoalPill" class="hero-goal-pill" onclick="openSettingsModal()" title="Click to customize your daily screen goal">Goal: 8h (0%)</button>
        <button id="heroWidgetPill" class="hero-goal-pill" onclick="toggleDesktopWidget()" title="Show or hide the compact always-on-top desktop mini-widget">Mini Widget: Off</button>
      </div>
    </div>

    <!-- 3. Metric Comparison Grid -->
    <div class="metric-grid">
      <div class="metric-box">
        <div class="metric-box-title">All Devices Added</div>
        <div id="metricRaw" class="metric-box-value">0m</div>
      </div>
      <div class="metric-box">
        <div class="metric-box-title text-orange">Screen Overlap</div>
        <div id="metricOverlap" class="metric-box-value text-orange">0m</div>
      </div>
    </div>

    <!-- 4. Multi-Screen Overlap Card -->
    <div class="ssi-card">
      <div class="ssi-top-row">
        <div class="ssi-label">Multi-Screen Overlap</div>
        <div id="ssiBadge" class="ssi-badge" style="background: rgba(48, 209, 88, 0.15); color: var(--green);">0.0% Good Focus</div>
      </div>
      <div id="ssiDescription" class="ssi-desc">
        Checking how often you use two screens at once...
      </div>
    </div>

    <!-- 4a. 24-Hour Cross-Device Overlap Timeline -->
    <div class="timeline-card" id="timelineCard">
      <div class="ssi-top-row">
        <div class="ssi-label">24-Hour Overlap Timeline</div>
        <div id="timelineHoverReadout" class="timeline-readout">24h interval view</div>
      </div>
      <div class="timeline-lanes" id="timelineLanes">
        <div class="timeline-row">
          <div class="timeline-lane-label">PC</div>
          <div class="timeline-track"></div>
        </div>
        <div class="timeline-row">
          <div class="timeline-lane-label">Mobile</div>
          <div class="timeline-track"></div>
        </div>
        <div class="timeline-row">
          <div class="timeline-lane-label text-orange">Overlap</div>
          <div class="timeline-track"></div>
        </div>
      </div>
      <div class="timeline-axis">
        <div></div>
        <div class="timeline-axis-ticks">
          <span>00:00</span>
          <span>06:00</span>
          <span>12:00</span>
          <span>18:00</span>
          <span>24:00</span>
        </div>
      </div>
    </div>

    <!-- 4b. 7-Day Screen Time Trend Card -->
    <div class="history-card" id="historyTrendCard">
      <div class="history-header">
        <div class="ssi-label">7-Day Screen Time Trend</div>
        <div class="history-meta">
          <span id="historyAvgLabel">Avg: 0m</span>
          <span id="historyDeltaBadge" class="history-delta-badge" style="display: none;">--</span>
        </div>
      </div>
      <div class="history-bars-grid" id="historyChartBars">
        <div style="grid-column: 1 / -1; text-align: center; color: var(--text-muted); font-size: 12px; align-self: center;">
          Loading 7-day history...
        </div>
      </div>
      <div class="history-legend">
        <div class="legend-items">
          <span><span class="legend-dot" style="background: linear-gradient(180deg, #0A84FF, #BF5AF2);"></span>Combined Time</span>
          <span><span class="legend-dot" style="background: #FF9F0A;"></span>Screen Overlap</span>
        </div>
        <span>Click any bar to inspect day</span>
      </div>
    </div>

    <!-- 4b2. Digital Wellbeing Style Weekly Report Card -->
    <div class="weekly-card" id="weeklyReportCard">
      <div class="ssi-top-row">
        <div class="ssi-label">Weekly Report</div>
        <span id="weeklyDeltaBadge" class="history-delta-badge" style="display: inline-block;">Loading...</span>
      </div>
      <div class="weekly-headline" id="weeklyHeadline">Calculating weekly comparison...</div>
      <div class="weekly-metrics-grid">
        <div class="weekly-stat-pill">
          <div class="weekly-stat-label">This Week</div>
          <div class="weekly-stat-val" id="weeklyCurrTotal">--</div>
        </div>
        <div class="weekly-stat-pill">
          <div class="weekly-stat-label">Last Week</div>
          <div class="weekly-stat-val" id="weeklyPrevTotal">--</div>
        </div>
        <div class="weekly-stat-pill">
          <div class="weekly-stat-label">Daily Avg</div>
          <div class="weekly-stat-val" id="weeklyDailyAvg">--</div>
        </div>
      </div>
      <div class="weekly-foot">
        <span id="weeklyWindowLabel">Mon - Sun comparison</span>
        <span id="weeklyTopAppLabel">Top app: --</span>
      </div>
    </div>

    <!-- 4c. Focus Score & Category Breakdown Card -->
    <div class="focus-card" id="focusCard">
      <div class="ssi-top-row">
        <div class="ssi-label">Focus Score</div>
        <div id="focusScoreBadge" class="ssi-badge" style="background: rgba(48, 209, 88, 0.15); color: var(--green);">0.0% Focus</div>
      </div>
      <div id="leisureBudgetBanner" style="display: none; margin: 8px 0 6px; padding: 7px 11px; border-radius: 10px; font-size: 12px; font-weight: 600;"></div>
      <div class="focus-bar-track" id="focusBar"></div>
      <div class="focus-grid" id="focusCategoriesGrid">
        <div style="grid-column: 1 / -1; color: var(--text-muted); font-size: 12px;">
          Loading app category breakdown...
        </div>
      </div>
      <div class="focus-apps-wrap" id="focusAppsWrap" style="display: none;">
        <div class="focus-apps-caption">
          <span>Top Apps by Category</span>
          <span>Click any app to reclassify</span>
        </div>
        <div class="focus-apps-list" id="focusAppsList"></div>
      </div>
    </div>

    <!-- 4d. Unified Cross-Device App Leaderboard Card -->
    <div class="leaderboard-card" id="appLeaderboardCard">
      <div class="ssi-top-row">
        <div class="ssi-label">App Usage Leaderboard</div>
        <div id="leaderboardSummaryBadge" class="ssi-badge" style="background: rgba(10, 132, 255, 0.14); color: var(--blue);">0 apps</div>
      </div>
      <div class="leaderboard-controls">
        <input
          type="text"
          id="leaderboardSearchInput"
          class="leaderboard-search"
          placeholder="Search apps..."
          oninput="onLeaderboardFilterInput(this.value)"
        />
        <div id="leaderboardDeviceFilter" class="leaderboard-device-pills" role="group" aria-label="Filter apps by device">
          <button type="button" class="leaderboard-dev-pill active" data-device-id="">All Devices</button>
        </div>
      </div>
      <div class="leaderboard-list" id="leaderboardRows">
        <div style="color: var(--text-muted); font-size: 12px;">Loading app leaderboard...</div>
      </div>
      <button type="button" id="leaderboardToggleBtn" class="leaderboard-expand-btn" style="display: none;" onclick="toggleLeaderboardExpand()">
        Show all apps
      </button>
    </div>

    <!-- 5. Connected Devices Section -->
    <div class="section-title-row">
      <div class="section-title">Connected Devices</div>
      <div class="section-actions">
        <a class="text-action-link" onclick="openRealityCardModal()" title="Export shareable Daily Reality Card">Reality Card</a>
        <a class="text-action-link" onclick="openExportModal('csv')" title="Filter and export session history as CSV">Export CSV</a>
        <a class="text-action-link" onclick="openPairingModal()">+ Pair Mobile</a>
      </div>
    </div>

    <div id="deviceList" class="device-list">
      <div style="text-align: center; color: var(--text-muted); padding: 18px; font-size: 13px;">
        Loading connected devices...
      </div>
    </div>

    <!-- 6. Smart TV Entertainment Hub -->
    <div class="section-title-row">
      <div class="section-title">Smart TV Entertainment</div>
      <div class="section-actions">
        <a class="text-action-link" onclick="openAddTvModal()">+ Add IP</a>
        <a class="text-action-link" onclick="scanNetworkTvs()">Scan Wi-Fi</a>
      </div>
    </div>

    <div class="card tv-card" id="tvCardContainer">
      <div style="display: flex; justify-content: space-between; align-items: center; gap: 8px;">
        <div style="display: flex; align-items: center; gap: 10px;">
          <div class="device-icon-badge badge-tv" style="width: 32px; height: 32px; border-radius: 9px;">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <rect x="2" y="4" width="20" height="14" rx="2"></rect>
              <line x1="8" y1="21" x2="16" y2="21"></line>
              <line x1="12" y1="18" x2="12" y2="21"></line>
            </svg>
          </div>
          <span id="tvName" style="font-size: 14px; font-weight: 600;">Smart TV Monitor</span>
        </div>
        <span id="tvStatusBadge" class="tv-status-badge tv-offline">Not Configured</span>
      </div>
      <div style="font-size: 12px; color: var(--text-secondary); line-height: 1.45;" id="tvDetails">
        Click Scan Wi-Fi while your Smart TV is turned on, or add its local IP manually.
      </div>
      <div id="tvControlsRow" style="display: none; gap: 8px; flex-wrap: wrap; align-items: center; margin-top: 8px;">
        <button type="button" class="btn-meta" id="btnTvModeToggle" onclick="togglePrimaryTvMode()">Mode: Personal (Auto)</button>
        <button type="button" class="btn-meta" id="btnTvWatchToggle" style="display: none;" onclick="togglePrimaryTvWatch()">I'm Watching TV</button>
      </div>
    </div>

    <!-- 7. Primary Action Button -->
    <button id="btnCalculate" class="btn-primary" onclick="calculateReality()" title="Refresh metrics (R)">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
        <polyline points="23 4 23 10 17 10"></polyline>
        <path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"></path>
      </svg>
      <span id="btnText">Calculate Reality</span>
    </button>

    <!-- Footer -->
    <div class="footer-note">
      OmniScreen Reality Hub &bull; Local Wi-Fi Network &bull; Zero External Telemetry<br>
      <span style="display: inline-block; margin-top: 5px; opacity: 0.85;">
        Export: <a href="javascript:void(0)" onclick="openRealityCardModal()" style="color: var(--blue); text-decoration: none; font-weight: 600;">Reality Card</a> &bull; <a href="javascript:void(0)" onclick="openExportModal('csv')" style="color: var(--blue); text-decoration: none; font-weight: 600;">CSV</a> &bull; <a href="javascript:void(0)" onclick="openExportModal('json')" style="color: var(--blue); text-decoration: none; font-weight: 600;">JSON</a>
      </span>
    </div>

  </div>

  <!-- Custom Delete Confirmation Modal -->
  <div id="deleteModal" class="modal-overlay" onclick="handleBackdropClick(event, closeDeleteModal)">
    <div class="modal-box">
      <div class="modal-title">Remove Device?</div>
      <div class="modal-desc" id="deleteModalDesc">
        Are you sure you want to remove this device and its recorded screen time sessions from Reality Hub?
      </div>
      <div class="modal-actions">
        <button class="modal-btn modal-btn-cancel" onclick="closeDeleteModal()">Cancel</button>
        <button class="modal-btn modal-btn-danger" id="btnConfirmDelete" onclick="confirmDeleteDevice()">Remove</button>
      </div>
    </div>
  </div>

  <!-- Custom Rename Modal -->
  <div id="renameModal" class="modal-overlay" onclick="handleBackdropClick(event, closeRenameModal)">
    <div class="modal-box">
      <div class="modal-title">Rename Device</div>
      <div class="modal-desc">
        Enter a clean display name for this device (for example, "Galaxy Phone" or "Workstation"):
      </div>
      <input type="text" id="renameInput" class="modal-input" placeholder="Device Name" onkeydown="if(event.key==='Enter') confirmRenameDevice()">
      <div class="modal-actions">
        <button class="modal-btn modal-btn-cancel" onclick="closeRenameModal()">Cancel</button>
        <button class="modal-btn modal-btn-primary" onclick="confirmRenameDevice()">Save Name</button>
      </div>
    </div>
  </div>

  <!-- Custom Manual Smart TV Modal -->
  <div id="addTvModal" class="modal-overlay" onclick="handleBackdropClick(event, closeAddTvModal)">
    <div class="modal-box">
      <div class="modal-title">Add Smart TV</div>
      <div class="modal-desc">
        Enter your Smart TV's local Wi-Fi IP address (found in TV Network Settings):
      </div>
      <input type="text" id="tvNameInput" class="modal-input" placeholder="Name (e.g. Living Room TV)">
      <input type="text" id="tvIpInput" class="modal-input" placeholder="IP Address (e.g. 192.168.1.50)" onkeydown="if(event.key==='Enter') confirmAddTv()">
      <div class="modal-actions">
        <button class="modal-btn modal-btn-cancel" onclick="closeAddTvModal()">Cancel</button>
        <button class="modal-btn modal-btn-primary" onclick="confirmAddTv()">Add TV</button>
      </div>
    </div>
  </div>

  <!-- Custom Pairing & Local QR Modal -->
  <div id="pairingModal" class="modal-overlay" onclick="handleBackdropClick(event, closePairingModal)">
    <div class="modal-box">
      <div class="modal-title">1-Tap Mobile Pairing</div>
      <div class="modal-desc">
        <b>Option 1:</b> Open OmniScreen on Android and tap <b>Auto-Detect PC Hub</b>.<br>
        <b>Option 2:</b> Scan this QR code with your phone camera to pair instantly over Wi-Fi:
      </div>
      <div class="qr-container">
        <div class="qr-image-frame" id="qrFrame">
          <img id="localQrImg" src="" alt="Local Wi-Fi Pairing QR Code" onerror="handleQrError()">
        </div>
        <div id="modalLanIpBadge" class="qr-address-badge">Detecting Wi-Fi IP...</div>
      </div>
      <div class="modal-actions">
        <button class="modal-btn modal-btn-cancel" onclick="copyLanAddress()">Copy Address</button>
        <button class="modal-btn modal-btn-primary" onclick="closePairingModal()">Done</button>
      </div>
    </div>
  </div>

  <!-- Custom Daily Reality Card Modal -->
  <div id="realityCardModal" class="modal-overlay" onclick="handleBackdropClick(event, closeRealityCardModal)">
    <div class="modal-box" style="max-width: 580px; padding: 22px;">
      <div class="modal-title">Daily Reality Card</div>
      <div class="modal-desc">
        Your verified cross-device screen time summary for today. Download or copy as an image:
      </div>
      <div style="width: 100%; border-radius: 12px; overflow: hidden; border: 1px solid rgba(255, 255, 255, 0.12); box-shadow: 0 10px 30px rgba(0,0,0,0.6); margin: 8px 0 12px; background: #0D0D11;">
        <canvas id="realityCardCanvas" width="1200" height="675" style="width: 100%; height: auto; display: block;"></canvas>
      </div>
      <div class="modal-actions" style="margin-top: 4px;">
        <button class="modal-btn modal-btn-cancel" onclick="closeRealityCardModal()">Close</button>
        <button class="modal-btn modal-btn-secondary" id="btnCopyCard" onclick="copyRealityCardImage()">Copy Image</button>
        <button class="modal-btn modal-btn-primary" id="btnDownloadCard" onclick="downloadRealityCardImage()">Download PNG</button>
      </div>
    </div>
  </div>

  <div id="exportModal" class="modal-overlay" onclick="handleBackdropClick(event, closeExportModal)">
    <div class="modal-box export-modal-box">
      <div class="modal-title">Export Session History</div>
      <div class="modal-desc">
        Choose a date scope, category, and format for your local session data.
      </div>
      <div class="export-group">
        <div class="settings-field-label">
          <span>Date Scope</span>
          <span id="exportDateHint" class="settings-field-hint">All history</span>
        </div>
        <div class="leaderboard-device-pills" id="exportDateScope" role="group" aria-label="Export date scope">
          <button type="button" class="leaderboard-dev-pill active" data-export-date="all" onclick="selectExportPill('date', 'all')">All History</button>
          <button type="button" class="leaderboard-dev-pill" data-export-date="day" onclick="selectExportPill('date', 'day')">Selected Day</button>
        </div>
      </div>
      <div class="export-group">
        <div class="settings-field-label"><span>Category</span></div>
        <div class="leaderboard-device-pills" id="exportCategory" role="group" aria-label="Export category">
          <button type="button" class="leaderboard-dev-pill active" data-export-category="" onclick="selectExportPill('category', '')">All</button>
          <button type="button" class="leaderboard-dev-pill" data-export-category="Focus" onclick="selectExportPill('category', 'Focus')">Focus</button>
          <button type="button" class="leaderboard-dev-pill" data-export-category="Leisure" onclick="selectExportPill('category', 'Leisure')">Leisure</button>
          <button type="button" class="leaderboard-dev-pill" data-export-category="Other" onclick="selectExportPill('category', 'Other')">Other</button>
        </div>
      </div>
      <div class="export-group">
        <div class="settings-field-label"><span>Format</span></div>
        <div class="leaderboard-device-pills" id="exportFormat" role="group" aria-label="Export format">
          <button type="button" class="leaderboard-dev-pill active" data-export-format="csv" onclick="selectExportPill('format', 'csv')">CSV</button>
          <button type="button" class="leaderboard-dev-pill" data-export-format="json" onclick="selectExportPill('format', 'json')">JSON</button>
        </div>
      </div>
      <div class="modal-actions">
        <button class="modal-btn modal-btn-cancel" onclick="closeExportModal()">Cancel</button>
        <a id="btnExportDownload" class="modal-btn modal-btn-primary" href="/api/export?format=csv" download title="Download selected export">Download CSV</a>
      </div>
    </div>
  </div>

  <!-- Daily Goal & Alerts Modal -->
  <div id="settingsModal" class="modal-overlay" onclick="handleBackdropClick(event, closeSettingsModal)">
    <div class="modal-box">
      <div class="modal-title">Daily Goal &amp; Alerts</div>
      <div class="modal-desc">
        Set your daily screen time goal and when to warn about using two screens at once. Saved locally.
      </div>
      <div class="settings-field-label">
        <span>Daily Screen Goal (minutes)</span>
        <span id="goalPreviewText" class="settings-field-hint">= 8h</span>
      </div>
      <input type="number" id="inputDailyGoal" class="modal-input" min="30" max="1440" step="15" value="480" oninput="updateGoalPreview()" onkeydown="if(event.key==='Enter') saveSettingsModal()">
      <div class="settings-field-label">
        <span>High Overlap Alert (%)</span>
        <span class="settings-field-hint">0 - 100%</span>
      </div>
      <input type="number" id="inputSsiThreshold" class="modal-input" min="0" max="100" step="0.5" value="25.0" onkeydown="if(event.key==='Enter') saveSettingsModal()">
      <div class="settings-field-label">
        <span>Auto-Pause When Idle (minutes)</span>
        <span class="settings-field-hint">1 - 60m</span>
      </div>
      <div class="leaderboard-device-pills" id="idlePresetPills" style="margin-bottom: 8px;">
        <button type="button" class="leaderboard-dev-pill" data-idle-mins="2" onclick="selectIdlePreset(2)">2m</button>
        <button type="button" class="leaderboard-dev-pill active" data-idle-mins="3" onclick="selectIdlePreset(3)">3m</button>
        <button type="button" class="leaderboard-dev-pill" data-idle-mins="5" onclick="selectIdlePreset(5)">5m</button>
        <button type="button" class="leaderboard-dev-pill" data-idle-mins="10" onclick="selectIdlePreset(10)">10m</button>
        <button type="button" class="leaderboard-dev-pill" data-idle-mins="15" onclick="selectIdlePreset(15)">15m</button>
      </div>
      <input type="number" id="inputIdleTimeout" class="modal-input" min="1" max="60" step="1" value="3" oninput="syncIdlePresetHighlight()" onkeydown="if(event.key==='Enter') saveSettingsModal()">
      <div class="settings-field-label">
        <span>Leisure Budget Alert (minutes, 0 = off)</span>
        <span class="settings-field-hint">Gentle focus guard</span>
      </div>
      <input type="number" id="inputLeisureBudget" class="modal-input" min="0" max="1440" step="15" value="0" onkeydown="if(event.key==='Enter') saveSettingsModal()">
      <label class="settings-toggle-row" for="inputWeeklyNotifications">
        <span>Sunday Weekly Report Notification</span>
        <input type="checkbox" id="inputWeeklyNotifications" checked>
      </label>
      <label class="settings-toggle-row" for="inputDesktopWidget">
        <span>Floating Desktop Mini-Widget</span>
        <input type="checkbox" id="inputDesktopWidget">
      </label>
      <div class="modal-actions">
        <button class="modal-btn modal-btn-cancel" onclick="closeSettingsModal()">Cancel</button>
        <button class="modal-btn modal-btn-primary" id="btnSaveSettings" onclick="saveSettingsModal()">Save Preferences</button>
      </div>
    </div>
  </div>

  <!-- App Category Override Modal -->
  <div id="categoryModal" class="modal-overlay" onclick="handleBackdropClick(event, closeCategoryModal)">
    <div class="modal-box">
      <div class="modal-title">Change App Category</div>
      <div class="modal-desc">
        Choose how <b id="categoryModalAppName">this app</b> counts toward your Focus Score (saved locally):
      </div>
      <div class="cat-choice-grid" id="categoryChoiceGrid">
        <button class="cat-choice-btn" data-cat-choice="Focus" onclick="submitCategoryOverride('Focus')">
          <span class="focus-cat-dot" style="background: #30D158;"></span>
          <span>Focus</span>
        </button>
        <button class="cat-choice-btn" data-cat-choice="Communication" onclick="submitCategoryOverride('Communication')">
          <span class="focus-cat-dot" style="background: #0A84FF;"></span>
          <span>Communication</span>
        </button>
        <button class="cat-choice-btn" data-cat-choice="Leisure" onclick="submitCategoryOverride('Leisure')">
          <span class="focus-cat-dot" style="background: #FF9F0A;"></span>
          <span>Leisure</span>
        </button>
        <button class="cat-choice-btn" data-cat-choice="Other" onclick="submitCategoryOverride('Other')">
          <span class="focus-cat-dot" style="background: #8E8E93;"></span>
          <span>Other</span>
        </button>
      </div>
      <div class="modal-actions">
        <button class="modal-btn modal-btn-cancel" onclick="submitCategoryOverride('Auto')">Reset Auto</button>
        <button class="modal-btn modal-btn-secondary" onclick="closeCategoryModal()">Cancel</button>
      </div>
    </div>
  </div>

  <!-- Pill Toast Notification -->
  <div id="toastPill" class="toast-pill">
    <span id="toastIcon"></span>
    <span id="toastMsg">Action complete</span>
  </div>

  <script>
    let isFetching = false;
    let pendingDeleteDeviceId = null;
    let pendingRenameDeviceId = null;
    let pendingCategoryApp = null;
    let currentLanIp = "127.0.0.1:8765";
    let localPcId = "";
    let devicesById = {};
    let latestRealityData = null;
    let latestHistoryData = null;
    let latestLeaderboardData = null;
    let selectedLeaderboardDeviceId = "";
    let leaderboardSearchQuery = "";
    let leaderboardExpanded = false;
    let currentSettings = { daily_goal_minutes: 480, ssi_alert_threshold: 25.0, idle_timeout_minutes: 3, leisure_alert_minutes: 0 };
    let weeklyNotificationsEnabled = true;
    let toastTimer = null;

    function getTodayLocalDateStr() {
      const d = new Date();
      const y = d.getFullYear();
      const m = String(d.getMonth() + 1).padStart(2, "0");
      const day = String(d.getDate()).padStart(2, "0");
      return `${y}-${m}-${day}`;
    }

    let selectedDate = getTodayLocalDateStr();

    function formatDisplayDateLabel(dateStr) {
      const today = getTodayLocalDateStr();
      if (dateStr === today) return "Today";
      const d = new Date(today + "T00:00:00");
      d.setDate(d.getDate() - 1);
      const y = d.getFullYear();
      const m = String(d.getMonth() + 1).padStart(2, "0");
      const day = String(d.getDate()).padStart(2, "0");
      if (dateStr === `${y}-${m}-${day}`) return "Yesterday";
      const parsed = new Date(dateStr + "T00:00:00");
      return parsed.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
    }

    function syncDateNavUI() {
      const today = getTodayLocalDateStr();
      const isToday = selectedDate >= today;
      if (isToday) selectedDate = today;

      const labelBtn = document.getElementById("dateDisplayBtn");
      const nextBtn = document.getElementById("btnNextDay");
      const todayPill = document.getElementById("btnTodayJump");
      const picker = document.getElementById("datePickerInput");

      if (labelBtn) labelBtn.innerText = formatDisplayDateLabel(selectedDate);
      if (nextBtn) nextBtn.disabled = isToday;
      if (todayPill) todayPill.style.display = isToday ? "none" : "inline-block";
      if (picker) {
        picker.max = today;
        picker.value = selectedDate;
      }
      updateExportModalUI();
    }

    function shiftSelectedDate(deltaDays) {
      const today = getTodayLocalDateStr();
      const d = new Date(selectedDate + "T00:00:00");
      d.setDate(d.getDate() + deltaDays);
      const y = d.getFullYear();
      const m = String(d.getMonth() + 1).padStart(2, "0");
      const day = String(d.getDate()).padStart(2, "0");
      const nextStr = `${y}-${m}-${day}`;
      if (nextStr > today) return;
      selectedDate = nextStr;
      syncDateNavUI();
      calculateReality(true);
    }

    function jumpToToday() {
      selectedDate = getTodayLocalDateStr();
      syncDateNavUI();
      calculateReality(true);
    }

    function openDatePicker() {
      const picker = document.getElementById("datePickerInput");
      if (!picker) return;
      picker.max = getTodayLocalDateStr();
      picker.value = selectedDate;
      if (typeof picker.showPicker === "function") {
        picker.showPicker();
      } else {
        picker.click();
      }
    }

    function onDatePickerChange(val) {
      if (!val) return;
      const today = getTodayLocalDateStr();
      selectedDate = val > today ? today : val;
      syncDateNavUI();
      calculateReality(true);
    }

    function selectHistoryDate(dateStr) {
      if (!dateStr) return;
      const today = getTodayLocalDateStr();
      selectedDate = dateStr > today ? today : dateStr;
      syncDateNavUI();
      if (latestHistoryData) renderHistoryTrend(latestHistoryData);
      calculateReality(true);
    }

    const SVG_CHECK = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#30D158" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>';
    const SVG_ALERT = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#FF453A" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>';
    const SVG_PC = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2"></rect><line x1="8" y1="21" x2="16" y2="21"></line><line x1="12" y1="17" x2="12" y2="21"></line></svg>';
    const SVG_PHONE = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="2" width="14" height="20" rx="2.5"></rect><line x1="12" y1="18" x2="12.01" y2="18"></line></svg>';
    const SVG_TV = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="20" height="14" rx="2"></rect><line x1="8" y1="21" x2="16" y2="21"></line><line x1="12" y1="18" x2="12" y2="21"></line></svg>';

    function showToast(msg, isError = false) {
      const toast = document.getElementById("toastPill");
      const icon = document.getElementById("toastIcon");
      const text = document.getElementById("toastMsg");

      icon.innerHTML = isError ? SVG_ALERT : SVG_CHECK;
      text.innerText = msg;

      toast.classList.add("visible");
      if (toastTimer) clearTimeout(toastTimer);
      toastTimer = setTimeout(() => {
        toast.classList.remove("visible");
      }, 3000);
    }

    function setHubOnlineState(isOnline) {
      const pill = document.getElementById("hubStatusPill");
      const text = document.getElementById("hubStatusText");
      if (isOnline) {
        pill.classList.remove("offline");
        text.innerText = "Live Sync";
      } else {
        pill.classList.add("offline");
        text.innerText = "Hub Offline";
      }
    }

    function handleBackdropClick(event, closeFn) {
      if (event.target === event.currentTarget) {
        closeFn();
      }
    }

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        closeDeleteModal();
        closeRenameModal();
        closePairingModal();
        closeAddTvModal();
        closeRealityCardModal();
        closeExportModal();
        closeSettingsModal();
        closeCategoryModal();
        return;
      }
      if (e.defaultPrevented || e.isComposing || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.target?.closest?.("input, textarea, select") || e.target?.isContentEditable) return;

      const key = e.key.toLowerCase();
      if (!["arrowleft", "arrowright", "r", "t"].includes(key)) return;
      const modalOpen = Array.from(document.querySelectorAll(".modal-overlay"))
        .some(modal => getComputedStyle(modal).display !== "none");
      if (modalOpen) return;

      if (key === "arrowleft") {
        shiftSelectedDate(-1);
      } else if (key === "arrowright" && !document.getElementById("btnNextDay").disabled) {
        shiftSelectedDate(1);
      } else if (key === "r") {
        calculateReality(false);
      } else if (key === "t" && selectedDate < getTodayLocalDateStr()) {
        jumpToToday();
      } else {
        return;
      }
      e.preventDefault();
    });

    async function calculateReality(silent = false) {
      if (isFetching) return;
      isFetching = true;
      const btn = document.getElementById("btnCalculate");
      const btnText = document.getElementById("btnText");
      if (!silent) {
        btn.style.opacity = "0.75";
        btnText.innerText = "Calculating Reality...";
      }

      try {
        const today = getTodayLocalDateStr();
        const url = selectedDate === today
          ? "/api/reality"
          : `/api/reality?date=${encodeURIComponent(selectedDate)}`;
        const res = await fetch(url, { cache: "no-store" });
        if (res.ok) {
          const data = await res.json();
          setHubOnlineState(true);
          renderReality(data);
          loadHistoryTrend();
          loadWeeklyReport();
          loadAppLeaderboard();
        } else {
          setHubOnlineState(false);
          if (!silent) showToast("Unable to read metrics from Reality Hub.", true);
        }
      } catch (e) {
        setHubOnlineState(false);
        if (!silent) showToast("Reality Hub is offline. Restart OmniScreen on your PC.", true);
      } finally {
        isFetching = false;
        btn.style.opacity = "1";
        btnText.innerText = "Calculate Reality";
      }
    }

    async function loadHistoryTrend() {
      try {
        const res = await fetch("/api/history?days=7", { cache: "no-store" });
        if (!res.ok) return;
        const data = await res.json();
        latestHistoryData = data;
        renderHistoryTrend(data);
      } catch (e) {}
    }

    async function loadWeeklyReport() {
      try {
        const res = await fetch(`/api/weekly-report?date=${encodeURIComponent(selectedDate)}`, { cache: "no-store" });
        if (!res.ok) return;
        const data = await res.json();
        renderWeeklyReport(data);
      } catch (e) {}
    }

    function renderWeeklyReport(data) {
      if (!data) return;
      if (data.notifications_enabled !== undefined) {
        weeklyNotificationsEnabled = Boolean(data.notifications_enabled);
      }
      const headlineEl = document.getElementById("weeklyHeadline");
      const badgeEl = document.getElementById("weeklyDeltaBadge");
      const currEl = document.getElementById("weeklyCurrTotal");
      const prevEl = document.getElementById("weeklyPrevTotal");
      const avgEl = document.getElementById("weeklyDailyAvg");
      const winEl = document.getElementById("weeklyWindowLabel");
      const topEl = document.getElementById("weeklyTopAppLabel");

      const curr = data.current_week || {};
      const prev = data.previous_week || {};
      if (headlineEl) headlineEl.innerText = data.notification_body || "Check your weekly report";
      if (currEl) currEl.innerText = curr.total_formatted || "0m";
      if (prevEl) prevEl.innerText = prev.active_days > 0 ? (prev.total_formatted || "0m") : "No baseline";
      if (avgEl) avgEl.innerText = curr.daily_avg_formatted || "0m";
      if (winEl) {
        const days = Number(data.compared_days || 7);
        winEl.innerText = `${curr.start_date || ""} to ${curr.end_date || ""} (${days}d)`;
      }
      if (topEl) {
        const top = Array.isArray(curr.top_apps) && curr.top_apps.length > 0 ? curr.top_apps[0] : null;
        topEl.innerText = top ? `Top: ${top.app_name} (${top.formatted})` : "Top app: --";
      }
      if (badgeEl) {
        if (data.direction === "baseline_missing") {
          badgeEl.innerText = "First Week";
          badgeEl.style.color = "#0A84FF";
          badgeEl.style.background = "rgba(10, 132, 255, 0.14)";
        } else if (data.direction === "less") {
          badgeEl.innerText = data.delta_percent !== null ? `${data.delta_percent}%` : "Down";
          badgeEl.style.color = "#30D158";
          badgeEl.style.background = "rgba(48, 209, 88, 0.14)";
        } else if (data.direction === "more") {
          badgeEl.innerText = data.delta_percent !== null ? `+${data.delta_percent}%` : "Up";
          badgeEl.style.color = "#FF9F0A";
          badgeEl.style.background = "rgba(255, 159, 10, 0.14)";
        } else {
          badgeEl.innerText = "Even";
          badgeEl.style.color = "#8E8E93";
          badgeEl.style.background = "rgba(142, 142, 147, 0.16)";
        }
      }
    }

    function renderHistoryTrend(data) {
      const container = document.getElementById("historyChartBars");
      const avgLabel = document.getElementById("historyAvgLabel");
      const deltaBadge = document.getElementById("historyDeltaBadge");
      if (!container) return;

      const items = data.history || [];
      if (avgLabel) {
        avgLabel.innerText = `Avg: ${data.average_true_exposure_formatted || "0m"}`;
      }

      if (deltaBadge) {
        if (data.delta_percent !== null && data.delta_percent !== undefined) {
          const sign = data.delta_percent > 0 ? "+" : "";
          deltaBadge.innerText = `${sign}${data.delta_percent}% vs yesterday`;
          deltaBadge.style.display = "inline-block";
          if (data.delta_percent <= 0) {
            deltaBadge.style.color = "#30D158";
            deltaBadge.style.background = "rgba(48, 209, 88, 0.14)";
          } else {
            deltaBadge.style.color = "#FF9F0A";
            deltaBadge.style.background = "rgba(255, 159, 10, 0.14)";
          }
        } else {
          deltaBadge.style.display = "none";
        }
      }

      const maxSec = Math.max(3600, ...items.map(d => d.true_exposure_seconds || 0));

      container.innerHTML = items.map(day => {
        const trueSec = day.true_exposure_seconds || 0;
        const overlapSec = Math.min(trueSec, day.second_screening_seconds || 0);
        const heightPct = trueSec > 0 ? Math.max(8, Math.round((trueSec / maxSec) * 100)) : 0;
        const overlapPct = trueSec > 0 ? Math.round((overlapSec / trueSec) * 100) : 0;
        const isSelected = day.date === selectedDate;
        const valLabel = trueSec > 0 ? escapeHtml(day.true_exposure_formatted) : "-";

        return `
          <div class="history-bar-col ${isSelected ? 'active' : ''}" onclick="selectHistoryDate('${escapeHtml(day.date)}')" title="${escapeHtml(day.date)}: ${escapeHtml(day.true_exposure_formatted)}">
            <div class="history-bar-val">${valLabel}</div>
            <div class="history-bar-track">
              <div class="history-bar-fill" style="height: ${heightPct}%;">
                ${overlapPct > 0 ? `<div class="history-bar-overlap" style="height: ${overlapPct}%;"></div>` : ''}
              </div>
            </div>
            <div class="history-bar-day">${escapeHtml(day.weekday)}</div>
          </div>
        `;
      }).join("");
    }

    function renderReality(data) {
      latestRealityData = data;
      document.getElementById("heroTime").innerText = data.true_exposure_formatted || "0m";
      const count = data.device_count || 0;
      const isToday = (data.date || selectedDate) === getTodayLocalDateStr();
      const dayPhrase = isToday ? "today" : `on ${formatDisplayDateLabel(data.date || selectedDate)}`;
      document.getElementById("heroSub").innerText = `Combined time across ${count} active device${count === 1 ? '' : 's'} ${dayPhrase}`;
      document.getElementById("metricRaw").innerText = data.raw_total_formatted || "0m";
      document.getElementById("metricOverlap").innerText = data.second_screening_formatted || "0m";

      if (data.lan_ip) {
        currentLanIp = `${data.lan_ip}:8765`;
        document.getElementById("modalLanIpBadge").innerText = currentLanIp;
      }

      const ssiBadge = document.getElementById("ssiBadge");
      const ssiDesc = document.getElementById("ssiDescription");
      const ssiVal = data.ssi_percent !== undefined ? data.ssi_percent : 0.0;
      const ssiStatus = data.ssi_status || "Good Focus";
      const ssiColor = data.ssi_color || "#30D158";

      ssiBadge.innerText = `${ssiVal}% ${ssiStatus}`;
      ssiBadge.style.color = ssiColor;
      ssiBadge.style.background = `${ssiColor}22`;
      ssiDesc.innerText = data.ssi_description || "Shows how often you used multiple screens at the same time.";

      if (data.settings) {
        currentSettings = {
          daily_goal_minutes: Number(data.settings.daily_goal_minutes) || 480,
          ssi_alert_threshold: data.settings.ssi_alert_threshold !== undefined ? Number(data.settings.ssi_alert_threshold) : 25.0,
          idle_timeout_minutes: Number(data.settings.idle_timeout_minutes) || 3,
          leisure_alert_minutes: Number(data.settings.leisure_alert_minutes) || 0,
        };
      }
      const goalMinutes = currentSettings.daily_goal_minutes || 480;
      const goalSeconds = Math.max(1800, goalMinutes * 60);
      const trueSec = data.true_exposure_seconds || 0;
      const ratio = Math.min(1.0, trueSec / goalSeconds);
      const offset = 452 - (ratio * 350);
      document.getElementById("heroDialProgress").style.strokeDashoffset = offset;

      const goalPill = document.getElementById("heroGoalPill");
      if (goalPill) {
        const pct = Math.round((trueSec / goalSeconds) * 100);
        const isOver = trueSec > goalSeconds;
        goalPill.innerText = isOver
          ? `Goal: ${formatGoalMinutes(goalMinutes)} (${pct}% - over target)`
          : `Goal: ${formatGoalMinutes(goalMinutes)} (${pct}%)`;
        goalPill.classList.toggle("over-goal", isOver);
      }

      if (data.local_pc_id) {
        localPcId = data.local_pc_id;
      }

      renderTimeline(data.timeline || {}, isToday);
      renderFocusBreakdown(data);
      renderDevices(data.devices || []);
    }

    function renderTimeline(timeline, isToday) {
      const container = document.getElementById("timelineLanes");
      const readout = document.getElementById("timelineHoverReadout");
      if (!container) return;

      if (readout) {
        readout.innerText = isToday ? "24h live interval view" : "24h historical view";
      }

      const now = new Date();
      const nowPct = ((now.getHours() * 3600 + now.getMinutes() * 60 + now.getSeconds()) / 86400.0) * 100.0;
      const nowMarker = isToday
        ? `<div class="timeline-now-marker" style="left: ${nowPct.toFixed(2)}%;" title="Current time"></div>`
        : "";

      const lanes = [
        { key: "pc", label: "PC", cls: "lane-pc", labelCls: "" },
        { key: "mobile", label: "Mobile", cls: "lane-mobile", labelCls: "" },
      ];
      if (Array.isArray(timeline.tv) && timeline.tv.length > 0) {
        lanes.push({ key: "tv", label: "TV", cls: "lane-tv", labelCls: "" });
      }
      lanes.push({ key: "overlap", label: "Overlap", cls: "lane-overlap", labelCls: "text-orange" });

      container.innerHTML = lanes.map(lane => {
        const segments = Array.isArray(timeline[lane.key]) ? timeline[lane.key] : [];
        const blocks = segments.map(seg => {
          const left = Math.max(0, Math.min(100, Number(seg.start_pct) || 0));
          const width = Math.max(0, Math.min(100 - left, Number(seg.width_pct) || 0));
          const summary = `${lane.label}: ${seg.start_time || ""} - ${seg.end_time || ""} (${seg.duration_formatted || "0m"})`;
          return `<div class="timeline-block ${lane.cls}" style="left: ${left}%; width: ${width}%;" data-summary="${escapeHtml(summary)}" title="${escapeHtml(summary)}"></div>`;
        }).join("");

        return `
          <div class="timeline-row">
            <div class="timeline-lane-label ${lane.labelCls}">${lane.label}</div>
            <div class="timeline-track">${nowMarker}${blocks}</div>
          </div>
        `;
      }).join("");
    }

    (function initTimelineHover() {
      const container = document.getElementById("timelineLanes");
      const readout = document.getElementById("timelineHoverReadout");
      if (!container || !readout) return;
      container.addEventListener("mouseover", (e) => {
        const block = e.target.closest(".timeline-block");
        if (block && block.dataset.summary) {
          readout.innerText = block.dataset.summary;
        }
      });
      container.addEventListener("mouseout", (e) => {
        if (e.target.closest(".timeline-block")) {
          const isToday = (latestRealityData && latestRealityData.date ? latestRealityData.date : selectedDate) === getTodayLocalDateStr();
          readout.innerText = isToday ? "24h live interval view" : "24h historical view";
        }
      });
    })();

    function renderDevices(devices) {
      const container = document.getElementById("deviceList");
      devicesById = {};

      if (!devices || devices.length === 0) {
        container.innerHTML = `
          <div style="text-align: center; color: var(--text-muted); padding: 18px; font-size: 13px;">
            No device activity recorded today yet.
          </div>`;
        return;
      }

      container.innerHTML = devices.map((dev, idx) => {
        devicesById[dev.device_id] = dev;
        const type = (dev.device_type || "pc").toLowerCase();
        const badgeClass = type === "pc" ? "badge-pc" : (type === "tv" ? "badge-tv" : "badge-phone");
        const icon = type === "pc" ? SVG_PC : (type === "tv" ? SVG_TV : SVG_PHONE);
        const apps = (dev.top_apps || []).slice(0, 3).map(a =>
          `<button type="button" class="app-pill app-pill-btn" data-cat-app="${escapeHtml(a.app_name)}" data-cat-val="${escapeHtml(a.category || 'Other')}" title="Category: ${escapeHtml(a.category || 'Other')} (click to change)">${escapeHtml(a.app_name)} (${escapeHtml(a.formatted)})</button>`
        ).join("");

        const isThisPc = (type === "pc" && localPcId && dev.device_id === localPcId);
        const thisPcBadge = isThisPc
          ? `<span style="margin-left: 6px; font-size: 10px; font-weight: 700; color: var(--blue); background: rgba(10, 132, 255, 0.14); padding: 2px 7px; border-radius: 999px; vertical-align: middle;">This PC</span>`
          : "";

        return `
          <div class="device-row">
            <div class="device-top-line">
              <div class="device-name-wrap">
                <div class="device-icon-badge ${badgeClass}">${icon}</div>
                <div>
                  <div class="device-name">${escapeHtml(dev.device_name)}${thisPcBadge}</div>
                  <div style="font-size: 11px; color: var(--text-muted);">${escapeHtml(type.toUpperCase())}</div>
                </div>
              </div>
              <div class="device-duration">${escapeHtml(dev.formatted)}</div>
            </div>
            ${apps ? `<div class="device-apps-pills">${apps}</div>` : ''}
            <div class="device-meta-actions">
              <span>ID: ${escapeHtml(dev.device_id)}</span>
              <div>
                ${type === "tv" ? `<button class="btn-meta" data-action="clear-day" data-id="${escapeHtml(dev.device_id)}">Clear Day</button>` : ""}
                <button class="btn-meta" data-action="rename" data-id="${escapeHtml(dev.device_id)}">Rename</button>
                <button class="btn-meta btn-danger" data-action="delete" data-id="${escapeHtml(dev.device_id)}">Remove</button>
              </div>
            </div>
          </div>
        `;
      }).join("");

      container.querySelectorAll("button[data-action]").forEach(btn => {
        btn.addEventListener("click", () => {
          const did = btn.getAttribute("data-id");
          const dev = devicesById[did];
          const dname = dev ? dev.device_name : did;
          const action = btn.getAttribute("data-action");
          if (action === "rename") {
            openRenameModal(did, dname);
          } else if (action === "clear-day") {
            clearDeviceSelectedDay(did, dname);
          } else {
            openDeleteModal(did, dname);
          }
        });
      });

      container.querySelectorAll("button[data-cat-app]").forEach(btn => {
        btn.addEventListener("click", () => {
          openCategoryModal(btn.getAttribute("data-cat-app"), btn.getAttribute("data-cat-val"));
        });
      });
    }

    function renderFocusBreakdown(data) {
      const badge = document.getElementById("focusScoreBadge");
      const bar = document.getElementById("focusBar");
      const grid = document.getElementById("focusCategoriesGrid");
      const appsWrap = document.getElementById("focusAppsWrap");
      const appsList = document.getElementById("focusAppsList");
      if (!badge || !bar || !grid) return;

      const score = data.focus_score_percent !== undefined ? Number(data.focus_score_percent) : 0.0;
      const cats = Array.isArray(data.categories) ? data.categories : [];
      const totalSec = cats.reduce((acc, c) => acc + (Number(c.seconds) || 0), 0);

      let badgeColor = "#8E8E93";
      if (totalSec > 0) {
        if (score >= 60) badgeColor = "#30D158";
        else if (score >= 35) badgeColor = "#0A84FF";
        else badgeColor = "#FF9F0A";
      }
      badge.innerText = `${score.toFixed(1)}% Focus`;
      badge.style.color = badgeColor;
      badge.style.background = `${badgeColor}22`;

      const leisureBanner = document.getElementById("leisureBudgetBanner");
      if (leisureBanner) {
        const limitMins = Number(data.leisure_alert_minutes || currentSettings.leisure_alert_minutes || 0);
        if (limitMins > 0) {
          const leisureFmt = data.leisure_formatted || "0m";
          const limitFmt = formatGoalMinutes(limitMins);
          const triggered = Boolean(data.leisure_alert_triggered);
          leisureBanner.style.display = "block";
          if (triggered) {
            leisureBanner.innerText = `Leisure budget reached: ${leisureFmt} / ${limitFmt} daily limit`;
            leisureBanner.style.color = "#FF9F0A";
            leisureBanner.style.background = "rgba(255, 159, 10, 0.14)";
          } else {
            leisureBanner.innerText = `Leisure budget: ${leisureFmt} / ${limitFmt}`;
            leisureBanner.style.color = "#8E8E93";
            leisureBanner.style.background = "rgba(255, 255, 255, 0.05)";
          }
        } else {
          leisureBanner.style.display = "none";
        }
      }

      if (totalSec <= 0) {
        bar.innerHTML = `<div class="focus-bar-seg" style="width: 100%; background: rgba(255,255,255,0.08);"></div>`;
        grid.innerHTML = `<div style="grid-column: 1 / -1; color: var(--text-muted); font-size: 12px;">No app activity recorded for this day yet.</div>`;
        if (appsWrap) appsWrap.style.display = "none";
        return;
      }

      bar.innerHTML = cats
        .filter(c => Number(c.seconds) > 0)
        .map(c => `<div class="focus-bar-seg" style="width: ${Math.max(2, Number(c.percent) || 0)}%; background: ${escapeHtml(c.color || '#8E8E93')};" title="${escapeHtml(c.category)}: ${escapeHtml(c.formatted)} (${c.percent}%)"></div>`)
        .join("");

      grid.innerHTML = cats.map(c => `
        <div class="focus-cat-item">
          <span class="focus-cat-name">
            <span class="focus-cat-dot" style="background: ${escapeHtml(c.color || '#8E8E93')};"></span>
            <span>${escapeHtml(c.category)}</span>
          </span>
          <span>${escapeHtml(c.formatted)} (${c.percent}%)</span>
        </div>
      `).join("");

      const apps = Array.isArray(data.classified_apps) ? data.classified_apps : [];
      if (appsWrap && appsList) {
        if (apps.length === 0) {
          appsWrap.style.display = "none";
        } else {
          appsWrap.style.display = "flex";
          appsList.innerHTML = apps.slice(0, 8).map(a => `
            <button type="button" class="focus-app-chip" data-cat-app="${escapeHtml(a.app_name)}" data-cat-val="${escapeHtml(a.category)}" title="${escapeHtml(a.formatted)} · Click to reclassify">
              <span class="focus-cat-dot" style="background: ${escapeHtml(a.color || '#8E8E93')};"></span>
              <span>${escapeHtml(a.app_name)}</span>
              <span class="focus-app-chip-tag">${escapeHtml(a.category)}</span>
            </button>
          `).join("");
          appsList.querySelectorAll("button[data-cat-app]").forEach(btn => {
            btn.addEventListener("click", () => {
              openCategoryModal(btn.getAttribute("data-cat-app"), btn.getAttribute("data-cat-val"));
            });
          });
        }
      }
    }

    async function loadAppLeaderboard() {
      try {
        const params = new URLSearchParams();
        if (selectedDate) {
          params.set("date", selectedDate);
        }
        if (selectedLeaderboardDeviceId) {
          params.set("device_id", selectedLeaderboardDeviceId);
        }
        const qs = params.toString();
        const url = qs ? `/api/apps?${qs}` : "/api/apps";
        const res = await fetch(url, { cache: "no-store" });
        if (!res.ok) return;
        const data = await res.json();
        latestLeaderboardData = data;
        syncLeaderboardDeviceOptions(Array.isArray(data.devices) ? data.devices : []);
        renderAppLeaderboard(data);
      } catch (e) {}
    }

    function syncLeaderboardDeviceOptions(devices) {
      const wrap = document.getElementById("leaderboardDeviceFilter");
      if (!wrap) return;
      const validIds = new Set(devices.map(d => d.device_id));
      if (selectedLeaderboardDeviceId && !validIds.has(selectedLeaderboardDeviceId)) {
        selectedLeaderboardDeviceId = "";
        loadAppLeaderboard();
        return;
      }
      const pills = [
        `<button type="button" class="leaderboard-dev-pill${selectedLeaderboardDeviceId === "" ? " active" : ""}" data-device-id="">All Devices</button>`
      ].concat(
        devices.map(d => {
          const active = selectedLeaderboardDeviceId === d.device_id ? " active" : "";
          return `<button type="button" class="leaderboard-dev-pill${active}" data-device-id="${escapeHtml(d.device_id)}">${escapeHtml(d.device_name)}</button>`;
        })
      );
      wrap.innerHTML = pills.join("");
    }

    const leaderboardFilterWrap = document.getElementById("leaderboardDeviceFilter");
    if (leaderboardFilterWrap) {
      leaderboardFilterWrap.addEventListener("click", (e) => {
        const btn = e.target.closest(".leaderboard-dev-pill");
        if (!btn) return;
        onLeaderboardDeviceChange(btn.dataset.deviceId || "");
      });
    }

    function onLeaderboardFilterInput(val) {
      leaderboardSearchQuery = (val || "").trim().toLowerCase();
      if (latestLeaderboardData) {
        renderAppLeaderboard(latestLeaderboardData);
      }
    }

    function onLeaderboardDeviceChange(devId) {
      selectedLeaderboardDeviceId = devId || "";
      leaderboardExpanded = false;
      loadAppLeaderboard();
    }

    function toggleLeaderboardExpand() {
      leaderboardExpanded = !leaderboardExpanded;
      if (latestLeaderboardData) {
        renderAppLeaderboard(latestLeaderboardData);
      }
    }

    function renderAppLeaderboard(data) {
      const badge = document.getElementById("leaderboardSummaryBadge");
      const list = document.getElementById("leaderboardRows");
      const toggleBtn = document.getElementById("leaderboardToggleBtn");
      if (!list) return;

      const allApps = Array.isArray(data.apps) ? data.apps : [];
      if (badge) {
        const count = Number(data.app_count || allApps.length || 0);
        const totalFmt = data.total_formatted || "0m";
        badge.innerText = `${count} app${count === 1 ? "" : "s"} · ${totalFmt}`;
      }

      const filtered = leaderboardSearchQuery
        ? allApps.filter(a => (a.app_name || "").toLowerCase().includes(leaderboardSearchQuery)
            || (a.category || "").toLowerCase().includes(leaderboardSearchQuery))
        : allApps;

      if (filtered.length === 0) {
        if (toggleBtn) toggleBtn.style.display = "none";
        list.innerHTML = `<div style="color: var(--text-muted); font-size: 12px;">${
          allApps.length === 0
            ? "No app usage recorded for this selection yet."
            : "No apps match your search filter."
        }</div>`;
        return;
      }

      const isSearching = Boolean(leaderboardSearchQuery);
      const visibleLimit = (leaderboardExpanded || isSearching) ? filtered.length : 6;
      const visible = filtered.slice(0, visibleLimit);
      const maxShare = Math.max(1, ...filtered.map(a => Number(a.share_percent) || 0));

      list.innerHTML = visible.map(app => {
        const color = app.color || "#8E8E93";
        const barPct = Math.max(4, Math.round(((Number(app.share_percent) || 0) / maxShare) * 100));
        const devBadges = (Array.isArray(app.devices) ? app.devices : []).map(d =>
          `<span class="leaderboard-dev-badge">${escapeHtml(d.device_name)}: ${escapeHtml(d.formatted)}</span>`
        ).join("");
        return `
          <div class="leaderboard-row">
            <div class="leaderboard-row-top">
              <div class="leaderboard-app-left">
                <span class="leaderboard-rank">#${Number(app.rank) || 0}</span>
                <button type="button" class="leaderboard-app-btn" data-cat-app="${escapeHtml(app.app_name)}" data-cat-val="${escapeHtml(app.category || 'Other')}" title="Click to change category">${escapeHtml(app.app_name)}</button>
                <span class="leaderboard-cat-tag" style="color: ${escapeHtml(color)}; background: ${escapeHtml(color)}22;">${escapeHtml(app.category || "Other")}</span>
              </div>
              <div class="leaderboard-metrics">
                ${escapeHtml(app.formatted)}<span class="leaderboard-share">(${app.share_percent}%)</span>
              </div>
            </div>
            <div class="leaderboard-bar-track">
              <div class="leaderboard-bar-fill" style="width: ${barPct}%; background: ${escapeHtml(color)};"></div>
            </div>
            ${devBadges ? `<div class="leaderboard-devices">${devBadges}</div>` : ""}
          </div>
        `;
      }).join("");

      list.querySelectorAll("button[data-cat-app]").forEach(btn => {
        btn.addEventListener("click", () => {
          openCategoryModal(btn.getAttribute("data-cat-app"), btn.getAttribute("data-cat-val"));
        });
      });

      if (toggleBtn) {
        if (!isSearching && filtered.length > 6) {
          toggleBtn.style.display = "block";
          toggleBtn.innerText = leaderboardExpanded ? "Show top 6" : `Show all ${filtered.length} apps`;
        } else {
          toggleBtn.style.display = "none";
        }
      }
    }

    function openCategoryModal(appName, currentCategory) {
      const modal = document.getElementById("categoryModal");
      const label = document.getElementById("categoryModalAppName");
      if (!modal || !appName) return;
      pendingCategoryApp = appName;
      if (label) label.innerText = appName;
      modal.querySelectorAll("button[data-cat-choice]").forEach(btn => {
        btn.classList.toggle("active", btn.getAttribute("data-cat-choice") === currentCategory);
      });
      modal.style.display = "flex";
    }

    function closeCategoryModal() {
      pendingCategoryApp = null;
      const modal = document.getElementById("categoryModal");
      if (modal) {
        modal.style.display = "none";
      }
    }

    async function submitCategoryOverride(category) {
      if (!pendingCategoryApp) return;
      const appName = pendingCategoryApp;
      try {
        const res = await fetch("/api/categories/override", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ app_name: appName, category }),
        });
        if (res.ok) {
          const data = await res.json();
          closeCategoryModal();
          showToast(
            category === "Auto"
              ? `Reset "${appName}" to automatic (${data.category}).`
              : `Moved "${appName}" to ${data.category}.`
          );
          calculateReality(true);
        } else if (res.status === 403) {
          showToast("Categories can only be changed from the host PC.", true);
        } else {
          showToast("Could not update app category.", true);
        }
      } catch (e) {
        showToast("Could not connect to Reality Hub.", true);
      }
    }

    function openDeleteModal(deviceId, deviceName) {
      pendingDeleteDeviceId = deviceId;
      document.getElementById("deleteModalDesc").innerText =
        `Remove "${deviceName}" and all of its recorded screen time sessions from Reality Hub?`;
      document.getElementById("deleteModal").style.display = "flex";
    }

    function closeDeleteModal() {
      pendingDeleteDeviceId = null;
      document.getElementById("deleteModal").style.display = "none";
    }

    async function confirmDeleteDevice() {
      if (!pendingDeleteDeviceId) return;
      const did = pendingDeleteDeviceId;
      closeDeleteModal();

      try {
        const res = await fetch(`/api/device/delete?device_id=${encodeURIComponent(did)}`, { method: "POST" });
        const body = await res.json().catch(() => ({}));
        if (res.ok) {
          showToast("Device removed successfully.");
          calculateReality(true);
        } else {
          showToast(body.detail || "Could not remove this device.", true);
        }
      } catch (e) {
        showToast("Cannot reach Reality Hub. Make sure OmniScreen is running.", true);
      }
    }

    function openRenameModal(deviceId, currentName) {
      pendingRenameDeviceId = deviceId;
      const input = document.getElementById("renameInput");
      input.value = currentName;
      document.getElementById("renameModal").style.display = "flex";
      setTimeout(() => {
        input.focus();
        input.select();
      }, 40);
    }

    function closeRenameModal() {
      pendingRenameDeviceId = null;
      document.getElementById("renameModal").style.display = "none";
    }

    async function confirmRenameDevice() {
      if (!pendingRenameDeviceId) return;
      const did = pendingRenameDeviceId;
      const newName = document.getElementById("renameInput").value.trim();
      if (!newName) {
        showToast("Please enter a device name.", true);
        return;
      }
      closeRenameModal();

      try {
        const res = await fetch(`/api/device/rename?device_id=${encodeURIComponent(did)}&new_name=${encodeURIComponent(newName)}`, { method: "POST" });
        const body = await res.json().catch(() => ({}));
        if (res.ok) {
          showToast(`Renamed device to "${newName}".`);
          calculateReality(true);
        } else {
          showToast(body.detail || "Could not rename device.", true);
        }
      } catch (e) {
        showToast("Cannot reach Reality Hub. Make sure OmniScreen is running.", true);
      }
    }

    async function openPairingModal() {
      const frame = document.getElementById("qrFrame");
      frame.innerHTML = `<img id="localQrImg" src="/api/qr?t=${Date.now()}" alt="Local Wi-Fi Pairing QR Code" onerror="handleQrError()">`;
      document.getElementById("pairingModal").style.display = "flex";

      try {
        const res = await fetch("/api/status", { cache: "no-store" });
        if (res.ok) {
          const st = await res.json();
          if (st.lan_ip) {
            currentLanIp = `${st.lan_ip}:${st.hub_port || 8765}`;
          }
          document.getElementById("modalLanIpBadge").innerText = currentLanIp;
          setHubOnlineState(true);
        }
      } catch (e) {
        setHubOnlineState(false);
        document.getElementById("modalLanIpBadge").innerText = "Hub Offline";
      }
    }

    function handleQrError() {
      const frame = document.getElementById("qrFrame");
      frame.innerHTML = `<div style="padding: 12px; color: #1C1C1E; font-weight: 600;">QR unavailable while Reality Hub is offline. Restart OmniScreen.</div>`;
    }

    function closePairingModal() {
      document.getElementById("pairingModal").style.display = "none";
    }

    function copyLanAddress() {
      if (navigator.clipboard) {
        navigator.clipboard.writeText(currentLanIp).then(() => {
          showToast(`Copied ${currentLanIp}`);
        }).catch(() => {
          showToast(`Hub Address: ${currentLanIp}`);
        });
      } else {
        showToast(`Hub Address: ${currentLanIp}`);
      }
    }

    function openAddTvModal() {
      document.getElementById("tvNameInput").value = "";
      document.getElementById("tvIpInput").value = "";
      document.getElementById("addTvModal").style.display = "flex";
      setTimeout(() => document.getElementById("tvIpInput").focus(), 40);
    }

    function closeAddTvModal() {
      document.getElementById("addTvModal").style.display = "none";
    }

    async function confirmAddTv() {
      const name = document.getElementById("tvNameInput").value.trim();
      const ip = document.getElementById("tvIpInput").value.trim();
      if (!ip) {
        showToast("Please enter the Smart TV IP address.", true);
        return;
      }
      try {
        const res = await fetch("/api/tv/add", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ device_name: name || null, ip_address: ip })
        });
        const body = await res.json().catch(() => ({}));
        if (res.ok) {
          closeAddTvModal();
          showToast(body.message || "Smart TV added.");
          loadTvStatus();
        } else {
          showToast(body.detail || "Could not add Smart TV.", true);
        }
      } catch (e) {
        showToast("Cannot reach Reality Hub.", true);
      }
    }

    async function scanNetworkTvs() {
      const badge = document.getElementById("tvStatusBadge");
      const details = document.getElementById("tvDetails");
      badge.className = "tv-status-badge tv-online";
      badge.innerText = "Scanning Wi-Fi...";
      details.innerText = "Probing SSDP and Smart TV ports on your local network...";

      try {
        const res = await fetch("/api/tv/scan", { method: "POST" });
        if (res.ok) {
          const data = await res.json();
          if (data.count > 0) {
            badge.innerText = `Found ${data.count} TV(s)`;
            details.innerText = `Monitoring: ${data.discovered.map(d => d.device_name).join(', ')}`;
            showToast(`Discovered ${data.count} Smart TV device(s) on Wi-Fi.`);
            loadTvStatus();
          } else {
            badge.className = "tv-status-badge tv-offline";
            badge.innerText = "No TV Found";
            details.innerText = "Ensure your TV is powered on and on the same Wi-Fi, or tap + Add IP.";
            showToast("No active Smart TVs answered on Wi-Fi.");
          }
        } else {
          badge.className = "tv-status-badge tv-offline";
          badge.innerText = "Scan Failed";
          showToast("Smart TV scan could not complete.", true);
        }
      } catch (e) {
        badge.className = "tv-status-badge tv-offline";
        badge.innerText = "Hub Offline";
        showToast("Reality Hub is offline.", true);
      }
    }

    let primaryTvState = null;

    async function clearDeviceSelectedDay(deviceId, deviceName) {
      const targetDate = (latestRealityData && latestRealityData.date) ? latestRealityData.date : selectedDate;
      try {
        const res = await fetch("/api/device/clear-day", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ device_id: deviceId, date: targetDate }),
        });
        if (res.ok) {
          showToast(`Cleared ${targetDate} sessions for ${deviceName}.`);
          calculateReality();
        } else {
          const err = await res.json().catch(() => ({}));
          showToast(err.detail || "Could not clear TV sessions.", true);
        }
      } catch (e) {
        showToast("Cannot reach Reality Hub.", true);
      }
    }

    async function togglePrimaryTvMode() {
      if (!primaryTvState) return;
      const nextMode = primaryTvState.tracking_mode === "shared" ? "personal" : "shared";
      try {
        const res = await fetch("/api/tv/mode", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ device_id: primaryTvState.device_id, tracking_mode: nextMode }),
        });
        if (res.ok) {
          showToast(nextMode === "shared"
            ? "TV set to Shared mode (family viewing won't auto-log)."
            : "TV set to Personal mode (tracks automatically when on).");
          await loadTvStatus();
        } else {
          showToast("Could not update TV mode.", true);
        }
      } catch (e) {
        showToast("Cannot reach Reality Hub.", true);
      }
    }

    async function togglePrimaryTvWatch() {
      if (!primaryTvState) return;
      const nextWatching = !Boolean(primaryTvState.manual_watch_active);
      try {
        const res = await fetch("/api/tv/watch", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ device_id: primaryTvState.device_id, watching: nextWatching }),
        });
        if (res.ok) {
          showToast(nextWatching
            ? "Counting your TV watch session (auto-stops when TV turns off)."
            : "Stopped counting TV watch session.");
          await loadTvStatus();
          calculateReality();
        } else {
          showToast("Could not toggle TV watch session.", true);
        }
      } catch (e) {
        showToast("Cannot reach Reality Hub.", true);
      }
    }

    async function loadTvStatus() {
      try {
        const res = await fetch("/api/tv/status", { cache: "no-store" });
        if (res.ok) {
          const data = await res.json();
          const tvs = data.tvs || [];
          const badge = document.getElementById("tvStatusBadge");
          const details = document.getElementById("tvDetails");
          const ctrlRow = document.getElementById("tvControlsRow");
          const modeBtn = document.getElementById("btnTvModeToggle");
          const watchBtn = document.getElementById("btnTvWatchToggle");
          if (tvs.length > 0) {
            const activeTv = tvs.find(t => t.is_online) || tvs[0];
            primaryTvState = activeTv;
            const isShared = activeTv.tracking_mode === "shared";
            const isWatching = Boolean(activeTv.manual_watch_active);
            if (activeTv.is_online && (!isShared || isWatching)) {
              badge.className = "tv-status-badge tv-online";
              badge.innerText = isShared ? "Watching Now" : "Active (Streaming)";
              details.innerText = isShared
                ? `${activeTv.device_name} (${activeTv.ip_address}) is counting your watch session until TV turns off.`
                : `${activeTv.device_name} (${activeTv.ip_address}) is actively on.`;
            } else if (activeTv.is_online && isShared) {
              badge.className = "tv-status-badge tv-offline";
              badge.innerText = "On LAN (Shared Paused)";
              details.innerText = `${activeTv.device_name} (${activeTv.ip_address}) is on, paused in Shared mode. Click I'm Watching TV if it's you.`;
            } else {
              badge.className = "tv-status-badge tv-offline";
              badge.innerText = "Standby (Screen Off)";
              details.innerText = `Monitoring ${tvs.length} Smart TV(s): ${tvs.map(t => t.device_name).join(', ')}.`;
            }
            if (ctrlRow && modeBtn && watchBtn) {
              ctrlRow.style.display = "flex";
              modeBtn.innerText = isShared ? "Mode: Shared (Manual)" : "Mode: Personal (Auto)";
              watchBtn.style.display = isShared ? "inline-flex" : "none";
              watchBtn.innerText = isWatching ? "Stop Watching" : "I'm Watching TV";
              watchBtn.style.color = isWatching ? "#FF453A" : "#30D158";
            }
          } else {
            primaryTvState = null;
            badge.className = "tv-status-badge tv-offline";
            badge.innerText = "Not Configured";
            details.innerText = "Click Scan Wi-Fi while your Smart TV is turned on, or add its local IP manually.";
            if (ctrlRow) ctrlRow.style.display = "none";
          }
        }
      } catch (e) {}
    }

    function openRealityCardModal() {
      const modal = document.getElementById("realityCardModal");
      if (modal) {
        modal.style.display = "flex";
        renderRealityCardCanvas();
      }
    }

    function closeRealityCardModal() {
      const modal = document.getElementById("realityCardModal");
      if (modal) {
        modal.style.display = "none";
      }
    }

    function openExportModal(format = "csv") {
      const modal = document.getElementById("exportModal");
      if (!modal) return;
      const fmt = format === "json" ? "json" : "csv";
      document.querySelectorAll("#exportFormat .leaderboard-dev-pill").forEach(btn => {
        btn.classList.toggle("active", btn.dataset.exportFormat === fmt);
      });
      updateExportModalUI();
      modal.style.display = "flex";
    }

    function closeExportModal() {
      const modal = document.getElementById("exportModal");
      if (modal) {
        modal.style.display = "none";
      }
    }

    function selectExportPill(group, value) {
      const attr = `data-export-${group}`;
      document.querySelectorAll(`#exportModal [${attr}]`).forEach(btn => {
        btn.classList.toggle("active", btn.getAttribute(attr) === value);
      });
      updateExportModalUI();
    }

    function buildExportUrl() {
      const fmtEl = document.querySelector("#exportFormat .leaderboard-dev-pill.active");
      const scopeEl = document.querySelector("#exportDateScope .leaderboard-dev-pill.active");
      const catEl = document.querySelector("#exportCategory .leaderboard-dev-pill.active");
      const fmt = fmtEl ? fmtEl.dataset.exportFormat : "csv";
      const scope = scopeEl ? scopeEl.dataset.exportDate : "all";
      const category = catEl ? catEl.dataset.exportCategory : "";
      const params = new URLSearchParams();
      params.set("format", fmt);
      if (scope === "day") {
        params.set("start_date", selectedDate);
        params.set("end_date", selectedDate);
      }
      if (category) params.set("category", category);
      return `/api/export?${params.toString()}`;
    }

    function updateExportModalUI() {
      const scopeEl = document.querySelector("#exportDateScope .leaderboard-dev-pill.active");
      const catEl = document.querySelector("#exportCategory .leaderboard-dev-pill.active");
      const fmtEl = document.querySelector("#exportFormat .leaderboard-dev-pill.active");
      const scope = scopeEl ? scopeEl.dataset.exportDate : "all";
      const category = catEl ? catEl.dataset.exportCategory : "";
      const fmt = fmtEl ? fmtEl.dataset.exportFormat : "csv";
      const hint = document.getElementById("exportDateHint");
      if (hint) hint.textContent = scope === "day" ? selectedDate : "All history";
      const link = document.getElementById("btnExportDownload");
      if (link) {
        link.href = buildExportUrl();
        link.textContent = `Download ${fmt.toUpperCase()}`;
        link.download = fmt === "json"
          ? `omniscreen_sessions_${scope === "day" ? selectedDate : "all"}${category ? "_" + category.toLowerCase() : ""}.json`
          : "";
      }
    }

    function formatGoalMinutes(totalMins) {
      const mins = Math.max(0, Math.round(Number(totalMins) || 0));
      const h = Math.floor(mins / 60);
      const m = mins % 60;
      if (h > 0 && m > 0) return `${h}h ${m}m`;
      if (h > 0) return `${h}h`;
      return `${m}m`;
    }

    function updateGoalPreview() {
      const input = document.getElementById("inputDailyGoal");
      const preview = document.getElementById("goalPreviewText");
      if (!input || !preview) return;
      const val = parseInt(input.value, 10);
      preview.innerText = Number.isFinite(val) && val >= 30 && val <= 1440
        ? `= ${formatGoalMinutes(val)}`
        : "30 - 1440 mins";
    }

    function syncIdlePresetHighlight() {
      const val = parseInt((document.getElementById("inputIdleTimeout") || {}).value || "", 10);
      document.querySelectorAll("#idlePresetPills .leaderboard-dev-pill").forEach(btn => {
        btn.classList.toggle("active", Number(btn.dataset.idleMins) === val);
      });
    }

    function selectIdlePreset(mins) {
      const idleInput = document.getElementById("inputIdleTimeout");
      if (idleInput) idleInput.value = mins;
      syncIdlePresetHighlight();
    }

    async function openSettingsModal() {
      const modal = document.getElementById("settingsModal");
      const goalInput = document.getElementById("inputDailyGoal");
      const ssiInput = document.getElementById("inputSsiThreshold");
      const idleInput = document.getElementById("inputIdleTimeout");
      const leisureInput = document.getElementById("inputLeisureBudget");
      const weeklyToggle = document.getElementById("inputWeeklyNotifications");
      const widgetToggle = document.getElementById("inputDesktopWidget");
      if (!modal) return;

      if (goalInput) goalInput.value = currentSettings.daily_goal_minutes;
      if (ssiInput) ssiInput.value = currentSettings.ssi_alert_threshold;
      if (idleInput) idleInput.value = currentSettings.idle_timeout_minutes || 3;
      if (leisureInput) leisureInput.value = Number(currentSettings.leisure_alert_minutes) || 0;
      if (weeklyToggle) weeklyToggle.checked = Boolean(weeklyNotificationsEnabled);
      if (widgetToggle) widgetToggle.checked = Boolean(desktopWidgetEnabled);
      syncIdlePresetHighlight();
      updateGoalPreview();
      modal.style.display = "flex";

      try {
        const [res, wRes, widRes] = await Promise.all([
          fetch("/api/settings", { cache: "no-store" }),
          fetch("/api/weekly-report", { cache: "no-store" }),
          fetch("/api/widget", { cache: "no-store" }),
        ]);
        if (res.ok) {
          const data = await res.json();
          currentSettings = {
            daily_goal_minutes: Number(data.daily_goal_minutes) || 480,
            ssi_alert_threshold: data.ssi_alert_threshold !== undefined ? Number(data.ssi_alert_threshold) : 25.0,
            idle_timeout_minutes: Number(data.idle_timeout_minutes) || 3,
            leisure_alert_minutes: Number(data.leisure_alert_minutes) || 0,
          };
          if (goalInput) goalInput.value = currentSettings.daily_goal_minutes;
          if (ssiInput) ssiInput.value = currentSettings.ssi_alert_threshold;
          if (idleInput) idleInput.value = currentSettings.idle_timeout_minutes;
          if (leisureInput) leisureInput.value = currentSettings.leisure_alert_minutes;
          syncIdlePresetHighlight();
          updateGoalPreview();
        }
        if (wRes.ok) {
          const wData = await wRes.json();
          if (wData.notifications_enabled !== undefined) {
            weeklyNotificationsEnabled = Boolean(wData.notifications_enabled);
            if (weeklyToggle) weeklyToggle.checked = weeklyNotificationsEnabled;
          }
        }
        if (widRes && widRes.ok) {
          const widData = await widRes.json();
          desktopWidgetEnabled = Boolean(widData.enabled);
          if (widgetToggle) widgetToggle.checked = desktopWidgetEnabled;
          syncWidgetPillUI();
        }
      } catch (e) {}
    }

    function closeSettingsModal() {
      const modal = document.getElementById("settingsModal");
      if (modal) {
        modal.style.display = "none";
      }
    }

    async function saveSettingsModal() {
      const goalInput = document.getElementById("inputDailyGoal");
      const ssiInput = document.getElementById("inputSsiThreshold");
      const idleInput = document.getElementById("inputIdleTimeout");
      const leisureInput = document.getElementById("inputLeisureBudget");
      const dailyGoal = parseInt(goalInput ? goalInput.value : "", 10);
      const ssiThreshold = parseFloat(ssiInput ? ssiInput.value : "");
      const idleTimeout = parseInt(idleInput ? idleInput.value : "", 10);
      const leisureBudget = parseInt(leisureInput ? leisureInput.value : "0", 10);

      if (!Number.isFinite(dailyGoal) || dailyGoal < 30 || dailyGoal > 1440) {
        showToast("Daily goal must be between 30 and 1440 minutes.", true);
        return;
      }
      if (!Number.isFinite(ssiThreshold) || ssiThreshold < 0 || ssiThreshold > 100) {
        showToast("Overlap alert limit must be between 0 and 100%.", true);
        return;
      }
      if (!Number.isFinite(idleTimeout) || idleTimeout < 1 || idleTimeout > 60) {
        showToast("Auto-pause timeout must be between 1 and 60 minutes.", true);
        return;
      }
      if (!Number.isFinite(leisureBudget) || leisureBudget < 0 || leisureBudget > 1440) {
        showToast("Leisure budget must be between 0 and 1440 minutes.", true);
        return;
      }

      try {
        const res = await fetch("/api/settings", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            daily_goal_minutes: dailyGoal,
            ssi_alert_threshold: ssiThreshold,
            idle_timeout_minutes: idleTimeout,
            leisure_alert_minutes: leisureBudget,
          }),
        });
        if (res.ok) {
          const body = await res.json();
          if (body.settings) {
            currentSettings = body.settings;
          }
          const weeklyToggle = document.getElementById("inputWeeklyNotifications");
          if (weeklyToggle) {
            weeklyNotificationsEnabled = Boolean(weeklyToggle.checked);
            await fetch("/api/weekly-report/preferences", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ enabled: weeklyNotificationsEnabled }),
            });
          }
          const widgetToggle = document.getElementById("inputDesktopWidget");
          if (widgetToggle) {
            const nextWidgetState = Boolean(widgetToggle.checked);
            if (nextWidgetState !== desktopWidgetEnabled) {
              await setDesktopWidgetEnabled(nextWidgetState, true);
            }
          }
          closeSettingsModal();
          showToast("Local preferences saved.");
          calculateReality(true);
        } else if (res.status === 403) {
          showToast("Preferences can only be changed from the host PC.", true);
        } else {
          showToast("Invalid preference values.", true);
        }
      } catch (e) {
        showToast("Could not connect to Reality Hub.", true);
      }
    }

    function renderRealityCardCanvas() {
      const canvas = document.getElementById("realityCardCanvas");
      if (!canvas) return;
      const ctx = canvas.getContext("2d");
      const W = 1200;
      const H = 675;

      // 1. Dark obsidian background
      ctx.fillStyle = "#0D0D12";
      ctx.fillRect(0, 0, W, H);

      // Subtle atmospheric top glow
      const grad = ctx.createRadialGradient(W / 2, 0, 10, W / 2, 0, 560);
      grad.addColorStop(0, "rgba(10, 132, 255, 0.20)");
      grad.addColorStop(0.5, "rgba(191, 90, 242, 0.08)");
      grad.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, W, H);

      // Perimeter border
      ctx.strokeStyle = "rgba(255, 255, 255, 0.10)";
      ctx.lineWidth = 2;
      ctx.strokeRect(24, 24, W - 48, H - 48);

      // 2. Header: Logo & Branding
      const rx = 72, ry = 72;
      ctx.lineWidth = 5;
      // Blue ring
      ctx.strokeStyle = "#0A84FF";
      ctx.beginPath();
      ctx.arc(rx, ry, 18, 0, Math.PI * 2);
      ctx.stroke();
      // Purple ring
      ctx.strokeStyle = "#BF5AF2";
      ctx.beginPath();
      ctx.arc(rx + 20, ry, 18, 0, Math.PI * 2);
      ctx.stroke();
      // Center green dot
      ctx.fillStyle = "#30D158";
      ctx.beginPath();
      ctx.arc(rx + 10, ry, 5, 0, Math.PI * 2);
      ctx.fill();

      // Brand Title
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "bold 26px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
      ctx.fillText("OmniScreen Reality", rx + 50, ry + 9);

      // Date string
      const data = latestRealityData || {};
      const targetDateObj = data.date ? new Date(data.date + "T00:00:00") : new Date();
      const dateStr = targetDateObj.toLocaleDateString("en-US", { weekday: "long", year: "numeric", month: "short", day: "numeric" });
      ctx.fillStyle = "#8E8E93";
      ctx.font = "500 18px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
      ctx.textAlign = "right";
      ctx.fillText(dateStr, W - 72, ry + 7);
      ctx.textAlign = "left";

      // Top divider
      ctx.strokeStyle = "rgba(255, 255, 255, 0.08)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(72, 120);
      ctx.lineTo(W - 72, 120);
      ctx.stroke();

      // 3. Hero True Exposure
      const trueTime = data.true_exposure_formatted || (document.getElementById("heroTime") ? document.getElementById("heroTime").innerText : "0m");
      const rawTime = data.raw_total_formatted || (document.getElementById("metricRaw") ? document.getElementById("metricRaw").innerText : "0m");
      const overlapTime = data.second_screening_formatted || (document.getElementById("metricOverlap") ? document.getElementById("metricOverlap").innerText : "0m");
      const ssiVal = data.ssi_percent !== undefined ? data.ssi_percent : (document.getElementById("ssiBadge") ? parseFloat(document.getElementById("ssiBadge").innerText) || 0 : 0);
      const ssiStatus = data.ssi_status || "Good Focus";
      const ssiColor = data.ssi_color || "#30D158";

      ctx.fillStyle = "#8E8E93";
      ctx.font = "600 13px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
      ctx.fillText("COMBINED SCREEN TIME (NO DOUBLE-COUNTING)", 72, 168);

      // Hero Number
      ctx.fillStyle = "#FFFFFF";
      ctx.font = "bold 82px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
      ctx.fillText(trueTime, 72, 256);

      // Subtitle
      ctx.fillStyle = "#636366";
      ctx.font = "400 17px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
      const devCount = data.device_count || (data.devices ? data.devices.length : 1);
      const devLabel = devCount === 1 ? "1 active device" : `${devCount} active devices`;
      ctx.fillText(`Combined active time across ${devLabel}`, 72, 296);

      // 4. Metric Comparison Boxes (3 columns)
      const colY = 340;
      const colH = 150;
      const colW = (W - 144 - 36) / 3;

      function drawCard(x, label, value, sub, valColor, borderGlow) {
        ctx.fillStyle = "rgba(22, 22, 28, 0.72)";
        ctx.fillRect(x, colY, colW, colH);
        ctx.strokeStyle = borderGlow || "rgba(255, 255, 255, 0.08)";
        ctx.lineWidth = 1;
        ctx.strokeRect(x, colY, colW, colH);

        ctx.fillStyle = "#8E8E93";
        ctx.font = "600 12px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
        ctx.fillText(label.toUpperCase(), x + 24, colY + 34);

        ctx.fillStyle = valColor || "#FFFFFF";
        ctx.font = "bold 36px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
        ctx.fillText(value, x + 24, colY + 88);

        ctx.fillStyle = "#636366";
        ctx.font = "400 14px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
        ctx.fillText(sub, x + 24, colY + 122);
      }

      // Col 1: Separate Device Sum
      drawCard(72, "Separate Device Sum", rawTime, "Added up separately (double-counted)", "#8E8E93");

      // Col 2: Screen Overlap
      drawCard(72 + colW + 18, "Screen Overlap", overlapTime, "Time on two screens at once", "#FF9F0A", "rgba(255, 159, 10, 0.28)");

      // Col 3: Overlap Score
      drawCard(72 + (colW + 18) * 2, "Overlap Score", `${Number(ssiVal).toFixed(1)}%`, ssiStatus, ssiColor, `${ssiColor}33`);

      // 5. Monitored Devices & Verification Footer
      const botY = 540;
      ctx.strokeStyle = "rgba(255, 255, 255, 0.08)";
      ctx.beginPath();
      ctx.moveTo(72, botY);
      ctx.lineTo(W - 72, botY);
      ctx.stroke();

      const devices = (data.devices || []).map(d => d.display_name || d.device_type || "Device");
      const devStr = devices.length > 0 ? devices.join("  •  ") : "Windows PC";
      ctx.fillStyle = "#8E8E93";
      ctx.font = "500 15px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
      ctx.fillText("Monitored: " + devStr, 72, botY + 46);

      ctx.fillStyle = "#48484A";
      ctx.font = "500 14px -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif";
      ctx.textAlign = "right";
      ctx.fillText("Local-First • Zero Cloud • github.com/aditya8242/omniscreen-agent", W - 72, botY + 46);
      ctx.textAlign = "left";
    }

    function downloadRealityCardImage() {
      const canvas = document.getElementById("realityCardCanvas");
      if (!canvas) return;
      const link = document.createElement("a");
      const targetDate = (latestRealityData && latestRealityData.date) ? latestRealityData.date : getTodayLocalDateStr();
      link.download = `OmniScreen-Reality-Card-${targetDate}.png`;
      link.href = canvas.toDataURL("image/png");
      link.click();
      showToast("Reality Card downloaded.");
    }

    function copyRealityCardImage() {
      const canvas = document.getElementById("realityCardCanvas");
      if (!canvas) return;
      if (!navigator.clipboard || typeof ClipboardItem === "undefined") {
        showToast("Clipboard copy not supported in this browser. Use Download instead.", true);
        return;
      }
      canvas.toBlob(blob => {
        if (!blob) {
          showToast("Could not generate image blob.", true);
          return;
        }
        navigator.clipboard.write([
          new ClipboardItem({ "image/png": blob })
        ]).then(() => {
          showToast("Reality Card copied to clipboard.");
        }).catch(() => {
          showToast("Clipboard write permission denied. Use Download instead.", true);
        });
      }, "image/png");
    }

    function escapeHtml(str) {
      if (str === null || str === undefined) return "";
      return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
    }

    // Apple-like fluid momentum scrolling for both precision trackpad and discrete mouse wheel
    (function initFluidScroll() {
      const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (reducedMotion) return;

      let targetY = window.scrollY;
      let currentY = window.scrollY;
      let rafId = null;
      let isAnimating = false;
      let lastTime = 0;
      let smoothRate = 0.105;

      function stopFluidScroll() {
        if (rafId) {
          window.cancelAnimationFrame(rafId);
          rafId = null;
        }
        isAnimating = false;
        lastTime = 0;
        currentY = window.scrollY;
        targetY = currentY;
      }

      function hasScrollableAncestor(el, deltaY) {
        let node = el;
        while (node && node !== document.body && node !== document.documentElement) {
          const overflowY = window.getComputedStyle(node).overflowY;
          if ((overflowY === "auto" || overflowY === "scroll") && node.scrollHeight > node.clientHeight) {
            const atTop = node.scrollTop <= 0 && deltaY < 0;
            const atBottom = node.scrollTop + node.clientHeight >= node.scrollHeight - 1 && deltaY > 0;
            if (!atTop && !atBottom) return true;
          }
          node = node.parentElement;
        }
        return false;
      }

      function step(now) {
        const dt = lastTime ? Math.min((now - lastTime) / 16.667, 2.5) : 1;
        lastTime = now;
        const maxScroll = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
        targetY = Math.max(0, Math.min(targetY, maxScroll));

        const diff = targetY - currentY;
        if (Math.abs(diff) < 0.35) {
          currentY = targetY;
          window.scrollTo({ top: targetY, behavior: "auto" });
          isAnimating = false;
          rafId = null;
          lastTime = 0;
          return;
        }

        const factor = 1 - Math.pow(1 - smoothRate, dt);
        currentY += diff * factor;
        window.scrollTo({ top: currentY, behavior: "auto" });
        rafId = window.requestAnimationFrame(step);
      }

      window.addEventListener("wheel", (e) => {
        if (e.ctrlKey || e.metaKey || e.altKey) return;
        if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) return;
        if (e.target && e.target.closest && e.target.closest(".modal-overlay")) return;
        if (hasScrollableAncestor(e.target, e.deltaY)) return;
        const maxScroll = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
        if (maxScroll <= 0) return;

        let dy = e.deltaY;
        const isTrackpad = e.deltaMode === 0 && Math.abs(dy) < 42;
        if (e.deltaMode === 1) dy *= 24;
        else if (e.deltaMode === 2) dy *= window.innerHeight * 0.85;

        if (isTrackpad) {
          dy *= 0.88;
          smoothRate = 0.26;
        } else {
          dy *= 0.62;
          smoothRate = 0.105;
        }

        e.preventDefault();
        if (!isAnimating) {
          currentY = window.scrollY;
          targetY = currentY;
          isAnimating = true;
        }
        targetY = Math.max(0, Math.min(targetY + dy, maxScroll));
        if (!rafId) {
          lastTime = 0;
          rafId = window.requestAnimationFrame(step);
        }
      }, { passive: false });

      window.addEventListener("scroll", () => {
        if (!isAnimating) {
          currentY = window.scrollY;
          targetY = window.scrollY;
        }
      }, { passive: true });
      window.addEventListener("touchstart", stopFluidScroll, { passive: true });
      window.addEventListener("keydown", (e) => {
        if (["PageUp", "PageDown", "Home", "End", "Space", "ArrowUp", "ArrowDown"].includes(e.code)) {
          stopFluidScroll();
        }
      });
      window.addEventListener("resize", stopFluidScroll, { passive: true });
    })();

    let desktopWidgetEnabled = false;

    function syncWidgetPillUI() {
      const pill = document.getElementById("heroWidgetPill");
      if (!pill) return;
      pill.textContent = desktopWidgetEnabled ? "Mini Widget: On" : "Mini Widget: Off";
      pill.classList.toggle("widget-active", desktopWidgetEnabled);
    }

    async function loadWidgetState() {
      try {
        const res = await fetch("/api/widget", { cache: "no-store" });
        if (res.ok) {
          const data = await res.json();
          desktopWidgetEnabled = Boolean(data.enabled);
          syncWidgetPillUI();
        }
      } catch (e) {}
    }

    async function setDesktopWidgetEnabled(enabled, silent = false) {
      try {
        const res = await fetch("/api/widget", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ enabled: Boolean(enabled) }),
        });
        if (res.ok) {
          const data = await res.json();
          desktopWidgetEnabled = Boolean(data.enabled);
          syncWidgetPillUI();
          if (!silent) {
            showToast(desktopWidgetEnabled ? "Floating widget shown." : "Floating widget hidden.");
          }
        } else if (res.status === 403 && !silent) {
          showToast("Floating widget can only be toggled from the host PC.", true);
        }
      } catch (e) {
        if (!silent) showToast("Could not connect to Reality Hub.", true);
      }
    }

    async function toggleDesktopWidget() {
      await setDesktopWidgetEnabled(!desktopWidgetEnabled, false);
    }

    // Initial load and silent background refresh
    syncDateNavUI();
    calculateReality(true);
    loadTvStatus();
    loadWidgetState();
    window.addEventListener("focus", loadWidgetState);
    setInterval(() => calculateReality(true), 10000);
    setInterval(loadTvStatus, 20000);
  </script>
</body>
</html>
"""
