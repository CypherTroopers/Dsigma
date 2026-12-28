// Inline symbols also work when the site is opened from a local directory.
document.body.insertAdjacentHTML("afterbegin", `
<svg aria-hidden="true" class="symbols" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <symbol id="i-summary" viewBox="0 0 24 24"><path d="M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z"/></symbol>
    <symbol id="i-chart" viewBox="0 0 24 24"><path d="M3 3v18h18 M7 16v-4m6 4V5m6 11V9"/></symbol>
    <symbol id="i-problem" viewBox="0 0 24 24"><path d="M10.3 4.2 2 18.4A1.8 1.8 0 0 0 3.6 21h16.8a1.8 1.8 0 0 0 1.6-2.6L13.7 4.2a2 2 0 0 0-3.4 0z M12 9v4m0 4h.01"/></symbol>
    <symbol id="i-solution" viewBox="0 0 24 24"><path d="M8.5 16.4c0-2-3.5-3.2-3.5-7.5a7 7 0 0 1 14 0c0 4.3-3.5 5.5-3.5 7.5z M9 19h6m-5 3h4"/></symbol>
    <symbol id="i-box" viewBox="0 0 24 24"><path d="M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5m-9 5v10 M7.5 4.5l9 5"/></symbol>
    <symbol id="i-users" viewBox="0 0 24 24"><path d="M12 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0z M1.5 20v-1.5C1.5 15 4.5 14 8 14s6.5 1 6.5 4.5V20 M16 3.5a3.8 3.8 0 0 1 0 7.2 M17 14c3.5.5 5 2.1 5 5.5"/></symbol>
    <symbol id="i-competitive" viewBox="0 0 24 24"><path d="M19 10A7 7 0 1 1 5 10a7 7 0 0 1 14 0z M7.5 15.5 6 22l6-2.6 6 2.6-1.5-6.5 M9 10l2 2 4-4"/></symbol>
    <symbol id="i-layers" viewBox="0 0 24 24"><path d="m2 7 10-5 10 5-10 5z M2 12l10 5 10-5M2 17l10 5 10-5"/></symbol>
    <symbol id="i-case" viewBox="0 0 24 24"><path d="M4 7h16q2 0 2 2v9q0 2-2 2H4q-2 0-2-2V9q0-2 2-2z M8 7V5q0-2 2-2h4q2 0 2 2v2 M2 12q10 4 20 0 M12 13v3"/></symbol>
    <symbol id="i-pie" viewBox="0 0 24 24"><path d="M10 3a9.5 9.5 0 1 0 11 11H10z M14 2v8h8a9.5 9.5 0 0 0-8-8z"/></symbol>
    <symbol id="i-team" viewBox="0 0 24 24"><path d="M15 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0z M8 19v-3a4 4 0 1 1 8 0v3 M3 5H2v8h3 M21 5h1v8h-3 M2 20v-1q0-4 4-4m16 5v-1q0-4-4-4"/></symbol>
    <symbol id="i-shield" viewBox="0 0 24 24"><path d="M12 2c3 2 6 3 9 3v6q0 7-9 11-9-4-9-11V5c3 0 6-1 9-3z M8.7 11.8l2.2 2.2 4.9-5"/></symbol>
    <symbol id="i-paper" viewBox="0 0 24 24"><path d="M5 2h9l5 5v15H5z M14 2v6h5 M9 12h6m-6 4h6"/></symbol>
    <symbol id="i-folder" viewBox="0 0 24 24"><path d="M2 6a2 2 0 0 1 2-2h5l3 3h8a2 2 0 0 1 2 2v9q0 2-2 2H4q-2 0-2-2z M2 10h20"/></symbol>
    <symbol id="i-info" viewBox="0 0 24 24"><path d="M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0z M12 11v5 M12 7h.01"/></symbol>
    <symbol id="i-press" viewBox="0 0 24 24"><path d="M5 21h15q2 0 2-2V7h-4 M5 21q-3 0-3-3V3h16v15q0 3 2 3 M6 7h8M6 11h3v4H6zM12 11h2m-2 4h2"/></symbol>
    <symbol id="i-wallet" viewBox="0 0 24 24"><path d="M20 8V6q0-2-2-1L5 7q-2 0-2 2v10q0 2 2 2h14q2 0 2-2V9H4 M21 13h-5a2 2 0 0 0 0 4h5"/></symbol>
    <symbol id="i-bank" viewBox="0 0 24 24"><path d="M2 9h20L12 3z M5 12v6m5-6v6m4-6v6m5-6v6 M2 21h20"/></symbol>
    <symbol id="i-coin" viewBox="0 0 24 24"><path d="M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0z M15 8h-4a2 2 0 0 0 0 4h2a2 2 0 0 1 0 4H9 M12 6v2m0 8v2"/></symbol>
    <symbol id="i-menu" viewBox="0 0 24 24"><path d="M3 5h18M3 12h18M3 19h18"/></symbol>
    <symbol id="i-close" viewBox="0 0 24 24"><path d="M5 5l14 14M19 5 5 19"/></symbol>
    <symbol id="i-check" viewBox="0 0 24 24"><path d="M4 12l5 5 11-11"/></symbol>
    <symbol id="i-down" viewBox="0 0 24 24"><path d="M6 9l6 6 6-6"/></symbol>
    <symbol id="i-card" viewBox="0 0 24 24"><path d="M2 4h20v16H2z M2 9h20 M6 15h4"/></symbol>
    <symbol id="i-out" viewBox="0 0 24 24"><path d="M5 19L19 5M6 5h13v13"/></symbol>
    <symbol id="i-expand" viewBox="0 0 24 24"><path d="M4 10V4h6m4 0h6v6M4 14v6h6m4 0h6v-6"/></symbol>
  </defs>
</svg>
`);
