import React from 'react';
import { createRoot } from 'react-dom/client';
import './style.css';

function App() {
  return (
    <main>
      <header><span className="eyebrow">RESEARCH WORKBENCH · SIH26141</span><h1>Quantum Signature Lab</h1></header>
      <section className="notice">
        <strong>Simulation environment</strong>
        <p>This project models quantum-state operations and QDS protocol behaviour. It is not a production cryptographic system or a formal security proof.</p>
      </section>
      <section className="grid">
        {[
          ['01', 'State Lab', 'Inspect states, Pauli operators, projectors and measurements.'],
          ['02', 'Protocol Workbench', 'Configure a documented protocol profile and honest verification flow.'],
          ['03', 'Attack Studio', 'Explore replay, forgery and impersonation under explicit attacker capabilities.'],
          ['04', 'Results', 'Review empirical rates, confidence intervals and computational cost.'],
        ].map(([n, title, body]) => <article key={n}><span>{n}</span><h2>{title}</h2><p>{body}</p><small>FOUNDATION · IN DEVELOPMENT</small></article>)}
      </section>
      <footer>Protocol profile: pending joint research review · No security claims are implied.</footer>
    </main>
  );
}

createRoot(document.getElementById('root')!).render(<React.StrictMode><App /></React.StrictMode>);
