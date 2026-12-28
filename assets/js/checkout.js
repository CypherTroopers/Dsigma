// Draft checkout. All state stays in this page, with no network requests.
(() => {
  'use strict';

  const byId = id => document.getElementById(id);
  const checkout = byId('checkout');
  if (!checkout) return;

  const all = selector => Array.from(checkout.querySelectorAll(selector));
  const value = id => byId(id).value.trim();
  const isCompany = () => value('kind') === 'entity';
  const methods = all('input[name="method"]');
  const paymentMethod = () => methods.find(input => input.checked).value;

  // Profile keys match <option> values. Property names match the input IDs.
  const profiles = {
    ready: {
      kind: 'individual', legal: 'Alex E.', status: 'non', location: 'outside',
      street: '18 Elm Lane', city: 'London', country: 'GB',
      region: '', zip: 'EX1 2AB', formed: 'SG'
    },
    pending: {
      kind: 'individual', legal: 'Ren S.', status: 'non', location: 'outside',
      street: '3-1', city: 'Tokyo', country: 'JP',
      region: 'Tokyo', zip: '000-0000', formed: 'SG'
    },
    mismatch: {
      kind: 'individual', legal: 'Sam E.', status: 'non', location: 'outside',
      street: '27 Elm Avenue', city: 'London', country: 'GB',
      region: '', zip: 'EX2 3AB', formed: 'SG'
    },
    blocked: {
      kind: 'individual', legal: 'Taylor E.', status: 'us', location: 'inside',
      street: '1 Elm Boulevard', city: 'New York', country: 'US',
      region: 'NY', zip: '00000', formed: 'US'
    },
    company: {
      kind: 'entity', legal: 'Corporate investor', status: 'non', location: 'outside',
      street: '81 Elm Walk', city: 'Singapore', country: 'SG',
      region: '', zip: '000000', formed: 'SG'
    }
  };
  const fields = Object.keys(profiles.ready);

  const messages = {
    ready: 'The details match the selected profile. You can now choose a payment method.',
    pending: 'This profile requires further review before you can select a payment method.',
    mismatch: 'The address differs from the one on the supporting document. Check the address before continuing.',
    blocked: 'This profile cannot proceed under the Reg S conditions shown here.'
  };

  // Keep these values in sync with the limits and price in the page.
  const minimumUSD = 1000;
  const maximumUSD = 10000000;
  const centsPerToken = 10;

  function renderRows(id, rows) {
    const list = byId(id);
    list.textContent = '';
    for (const [label, text] of rows) {
      const row = document.createElement('div');
      const term = document.createElement('dt');
      const description = document.createElement('dd');
      term.textContent = label;
      description.textContent = text;
      row.append(term, description);
      list.appendChild(row);
    }
  }

  // Investor details and profile review
  function updateApplicantType() {
    const company = isCompany();
    all('.org').forEach(node => { node.hidden = !company; });
    all('.res').forEach(node => { node.hidden = company; });
  }

  function loadProfile() {
    const profile = profiles[value('sample')];
    for (const id of fields) {
      byId(id).value = profile[id];
      byId(id).removeAttribute('aria-invalid');
    }
    byId('kycerror').hidden = true;
    updateApplicantType();
  }

  function appliesToApplicant(id) {
    return id !== 'formed' || isCompany();
  }

  function validateApplicant() {
    const missing = fields.filter(id => id !== 'region' && appliesToApplicant(id) && !value(id));
    for (const id of fields) {
      byId(id).setAttribute('aria-invalid', String(missing.includes(id)));
    }
    byId('kycerror').hidden = missing.length === 0;
    if (missing.length) byId(missing[0]).focus();
    return missing.length === 0;
  }

  function profileStatus() {
    if (value('status') === 'us' || value('location') === 'inside' ||
        value('country') === 'US' || (isCompany() && value('formed') === 'US')) {
      return 'blocked';
    }

    const key = value('sample');
    if (key === 'mismatch') return 'mismatch';
    if (key !== 'ready' && key !== 'company') return 'pending';

    const matches = fields.filter(appliesToApplicant).every(id => value(id) === profiles[key][id]);
    return matches ? 'ready' : 'pending';
  }

  function renderProfileReview() {
    const status = profileStatus();
    const ready = status === 'ready';
    const address = ['street', 'city', 'region', 'zip', 'country']
      .map(value).filter(Boolean).join(', ');

    const checks = {
      ready:    ['Profile match', 'Match', 'Match'],
      pending:  ['Review needed', 'Review needed', 'Review needed'],
      blocked:  ['Restricted', 'Not checked', 'Not checked'],
      mismatch: ['Review needed', 'Match', 'Does not match']
    };
    const [investor, identity, evidence] = checks[status];

    byId('resultmsg').className = ready ? 'note info' : 'note risk';
    byId('resultmsg').textContent = messages[status];
    renderRows('checks', [
      ['Applicant', value('legal')],
      ['Investor status', investor],
      [isCompany() ? 'Company and owners' : 'Identity document', identity],
      ['Address on file', address],
      ['Address evidence', evidence]
    ]);
    byId('continue').hidden = !ready;
    byId('continue').disabled = !ready;
  }

  // Payment estimate. Parse whole cents before rounding down to whole tokens.
  function quote() {
    const input = value('amount');
    if (!/^(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?$/.test(input)) return null;

    const [whole, fraction = ''] = input.replace(/,/g, '').split('.');
    const cents = Number(whole) * 100 + Number(fraction.padEnd(2, '0'));
    if (!Number.isSafeInteger(cents) || cents < minimumUSD * 100 || cents > maximumUSD * 100) {
      return null;
    }

    return {
      usd: (cents / 100).toLocaleString('en-US', { style: 'currency', currency: 'USD' }),
      dsx: Math.floor(cents / centsPerToken).toLocaleString('en-US') + ' DSX'
    };
  }

  function renderPayment() {
    const estimate = quote();
    const method = paymentMethod();
    byId('amountError').hidden = Boolean(estimate);
    byId('amount').setAttribute('aria-invalid', String(!estimate));
    byId('reviewbtn').disabled = !estimate;
    byId('tokens').textContent = estimate ? estimate.dsx : '—';
    byId('methodhelp').textContent = method === 'USD'
      ? 'Bank transfer instructions and fees are subject to confirmation.'
      : 'The network, exchange rate and fees for ' + method + ' are subject to confirmation.';
  }

  function renderPaymentReview() {
    const estimate = quote();
    const method = paymentMethod();
    const rows = [
      ['Applicant', value('legal')],
      ['Profile review', 'Details match'],
      ['Payment method', method === 'USD' ? 'USD bank transfer' : method]
    ];
    if (method !== 'USD') rows.push(['Network and rate', 'To be confirmed']);
    rows.push(
      ['Amount before fees', estimate.usd + ' USD'],
      ['Fees', 'To be confirmed'],
      ['Estimated tokens', estimate.dsx],
      ['Delivery wallet', 'To be confirmed']
    );
    renderRows('reviewdata', rows);
  }

  // Stages follow the markup order, including the zero-based data-back values.
  const stages = all('.stage');
  const steps = all('.steps > div');
  const [applicant, result, payment, review, done] = stages;

  function showStage(stage, focus = true) {
    if ((stage === payment || stage === review) && profileStatus() !== 'ready') stage = result;
    if (stage === review && !quote()) stage = payment;

    byId('ack').checked = false;
    byId('finishbtn').disabled = true;
    stages.forEach(node => { node.hidden = node !== stage; });
    const current = stages.indexOf(stage);
    steps.forEach((step, index) => {
      step.className = index < current ? 'past' : index === current ? 'on' : '';
      if (index === current) step.setAttribute('aria-current', 'step');
      else step.removeAttribute('aria-current');
    });

    if (stage === result) renderProfileReview();
    if (stage === payment) renderPayment();
    if (stage === review) renderPaymentReview();

    if (focus) {
      const heading = stage.querySelector('h3');
      heading.tabIndex = -1;
      heading.focus({ preventScroll: true });
      checkout.querySelector('.steps').scrollIntoView({ block: 'start' });
    }
  }

  function clearDetails() {
    byId('sample').value = 'ready';
    loadProfile();
    byId('amount').value = String(minimumUSD);
    methods.forEach((input, index) => { input.checked = index === 0; });
    for (const id of ['resultmsg', 'checks', 'reviewdata', 'tokens', 'methodhelp']) {
      byId(id).textContent = '';
    }
  }

  function reset(focus = false) {
    clearDetails();
    showStage(applicant, focus);
  }

  byId('sample').onchange = loadProfile;
  byId('kind').onchange = updateApplicantType;
  byId('details').oninput = event => {
    event.target.removeAttribute('aria-invalid');
    byId('kycerror').hidden = true;
  };
  byId('check').onclick = () => {
    if (validateApplicant()) showStage(result);
  };
  byId('continue').onclick = () => {
    if (profileStatus() === 'ready') showStage(payment);
  };
  methods.forEach(input => { input.onchange = renderPayment; });
  byId('amount').oninput = renderPayment;
  byId('reviewbtn').onclick = () => {
    if (quote()) showStage(review);
  };
  byId('ack').onchange = () => {
    byId('finishbtn').disabled = !byId('ack').checked;
  };
  byId('finishbtn').onclick = () => {
    if (!byId('ack').checked || !quote() || profileStatus() !== 'ready') return;
    clearDetails();
    showStage(done);
  };

  all('.reset').forEach(button => { button.onclick = () => reset(true); });
  all('[data-back]').forEach(button => {
    button.onclick = () => showStage(stages[Number(button.dataset.back)]);
  });

  checkout.addEventListener('leave', () => reset());
  window.addEventListener('pagehide', () => reset());
  window.addEventListener('pageshow', event => {
    if (event.persisted) reset();
  });

  reset();
  byId('checkout-form').hidden = false;
})();
