import { useRef, useState, type KeyboardEvent } from 'react';
import type { ExperimentResult, TabId } from './api/types';
import { NoticeBanner } from './components/NoticeBanner';
import { DEMO_EXPERIMENTS } from './data/demoFixtures';
import { AttackStudioPage } from './pages/AttackStudioPage';
import { MethodologyPage } from './pages/MethodologyPage';
import { OverviewPage } from './pages/OverviewPage';
import { ProtocolWorkbenchPage } from './pages/ProtocolWorkbenchPage';
import { ResultsPage } from './pages/ResultsPage';
import { StateLabPage } from './pages/StateLabPage';

const TABS: { id: TabId; label: string }[] = [
  { id: 'overview', label: 'Overview' },
  { id: 'state-lab', label: 'State Lab' },
  { id: 'protocol', label: 'Protocol Workbench' },
  { id: 'attack', label: 'Attack Studio' },
  { id: 'results', label: 'Results' },
  { id: 'methodology', label: 'Methodology' },
];

export function App() {
  const [activeTab, setActiveTab] = useState<TabId>('overview');
  const [latestExperiment, setLatestExperiment] = useState<ExperimentResult | null>(null);
  const [history, setHistory] = useState<ExperimentResult[]>([]);
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([]);

  function handleExperimentComplete(result: ExperimentResult) {
    setLatestExperiment(result);
    setHistory((prev) => [result, ...prev.slice(0, 19)]);
  }

  function handleLoadDemoFixtures() {
    setHistory((prev) => {
      const existingIds = new Set(prev.map((item) => item.experiment_id));
      const newDemos = DEMO_EXPERIMENTS.filter((d) => !existingIds.has(d.experiment_id));
      return [...newDemos, ...prev].slice(0, 20);
    });
    setLatestExperiment((prev) => prev ?? DEMO_EXPERIMENTS[0]);
  }

  function handleTabKeyDown(e: KeyboardEvent<HTMLButtonElement>, idx: number) {
    let nextIdx: number | null = null;
    if (e.key === 'ArrowRight') nextIdx = (idx + 1) % TABS.length;
    else if (e.key === 'ArrowLeft') nextIdx = (idx - 1 + TABS.length) % TABS.length;
    else if (e.key === 'Home') nextIdx = 0;
    else if (e.key === 'End') nextIdx = TABS.length - 1;

    if (nextIdx !== null) {
      e.preventDefault();
      setActiveTab(TABS[nextIdx].id);
      tabRefs.current[nextIdx]?.focus();
    }
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand-row">
            <div>
              <span className="brand-eyebrow">Research &amp; Educational Workbench</span>
              <h1 className="brand-title">Quantum Signature Lab</h1>
            </div>
            <div className="brand-meta">
              Profile: wallden_p1_educational · API: /api/v1
            </div>
          </div>

          <nav aria-label="Workbench sections">
            <div className="tablist" role="tablist">
              {TABS.map((tab, idx) => {
                const selected = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    ref={(el) => {
                      tabRefs.current[idx] = el;
                    }}
                    id={`tab-${tab.id}`}
                    type="button"
                    role="tab"
                    aria-selected={selected}
                    aria-controls={`panel-${tab.id}`}
                    tabIndex={selected ? 0 : -1}
                    className="tab-btn"
                    onClick={() => setActiveTab(tab.id)}
                    onKeyDown={(e) => handleTabKeyDown(e, idx)}
                  >
                    {tab.label}
                  </button>
                );
              })}
            </div>
          </nav>
        </div>
      </header>

      <main
        id={`panel-${activeTab}`}
        role="tabpanel"
        aria-labelledby={`tab-${activeTab}`}
        className="main-content"
      >
        <NoticeBanner />

        {activeTab === 'overview' && (
          <OverviewPage
            onNavigate={setActiveTab}
            latestExperiment={latestExperiment}
            onLoadDemoFixtures={handleLoadDemoFixtures}
          />
        )}
        {activeTab === 'state-lab' && <StateLabPage />}
        {activeTab === 'protocol' && (
          <ProtocolWorkbenchPage
            onExperimentComplete={handleExperimentComplete}
            onOpenResults={() => setActiveTab('results')}
          />
        )}
        {activeTab === 'attack' && (
          <AttackStudioPage
            onExperimentComplete={handleExperimentComplete}
            onOpenResults={() => setActiveTab('results')}
          />
        )}
        {activeTab === 'results' && (
          <ResultsPage
            latestExperiment={latestExperiment}
            history={history}
            onSelectExperiment={setLatestExperiment}
            onLoadDemoFixtures={handleLoadDemoFixtures}
            onNavigate={setActiveTab}
          />
        )}
        {activeTab === 'methodology' && <MethodologyPage />}
      </main>

      <footer className="app-footer">
        <div className="app-footer-inner">
          <span>
            Quantum Signature Lab · Profile: <span className="mono">wallden_p1_educational</span>
          </span>
          <span>
            Simulation only — no production security or formal proof claims are implied.
          </span>
        </div>
      </footer>
    </div>
  );
}
