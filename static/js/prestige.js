document.addEventListener('DOMContentLoaded', () => {
    const calcForm = document.getElementById('reservation-calc');
    if (calcForm) {
        const dailyRate = parseFloat(calcForm.dataset.dailyRate || 85000);
        const deposit = parseFloat(calcForm.dataset.deposit || 150000);
        const daysInput = document.getElementById('calc-days');
        const pickupInput = document.getElementById('pickup-datetime');
        const dropoffInput = document.getElementById('dropoff-datetime');
        const today = new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0,16);
        if (pickupInput) pickupInput.min = today;
        if (dropoffInput) dropoffInput.min = today;
        const whiteGloveCheck = document.getElementById('addon-whiteglove');
        const chauffeurCheck = document.getElementById('addon-chauffeur');
        const insuranceCheck = document.getElementById('addon-insurance');
        const promoInput = document.getElementById('promo-code');

        const updateQuote = () => {
            let days = Math.max(1, parseInt(daysInput?.value || 1));
            if (pickupInput?.value && dropoffInput?.value) {
                const duration = (new Date(dropoffInput.value) - new Date(pickupInput.value)) / 86400000;
                if (duration > 0) days = Math.max(1, Math.ceil(duration));
                if (daysInput) daysInput.value = String(days);
            }
            const base = dailyRate * days;
            let addons = 0;
            if (whiteGloveCheck?.checked) addons += 5000;
            if (chauffeurCheck?.checked) addons += 12000 * days;
            if (insuranceCheck?.checked) addons += 4500 * days;

            const gst = Math.round((base + addons) * 0.18);
            const total = base + addons + gst + deposit;

            const fmt = (n) => '₹' + n.toLocaleString('en-IN');
            if (document.getElementById('out-base')) document.getElementById('out-base').textContent = fmt(base);
            if (document.getElementById('out-addons')) document.getElementById('out-addons').textContent = fmt(addons);
            if (document.getElementById('out-gst')) document.getElementById('out-gst').textContent = fmt(gst);
            if (document.getElementById('out-total')) document.getElementById('out-total').textContent = fmt(total);

            const proceedBtn = document.getElementById('proceed-checkout-btn');
            if (proceedBtn) {
                const baseHref = proceedBtn.dataset.baseHref;
                const wg = whiteGloveCheck?.checked ? '1' : '0';
                const ch = chauffeurCheck?.checked ? '1' : '0';
                const ins = insuranceCheck?.checked ? '1' : '0';
                const validDates = pickupInput?.value && dropoffInput?.value && new Date(dropoffInput.value) > new Date(pickupInput.value) && new Date(pickupInput.value) >= new Date();
                const promo = promoInput?.value?.trim() || '';
                proceedBtn.href = validDates ? `${baseHref}?pickup=${encodeURIComponent(pickupInput.value.replace('T',' '))}&dropoff=${encodeURIComponent(dropoffInput.value.replace('T',' '))}&white_glove=${wg}&chauffeur=${ch}&insurance=${ins}&promo=${encodeURIComponent(promo)}` : '#';
                proceedBtn.style.opacity = validDates ? '1' : '.5';
                proceedBtn.setAttribute('aria-disabled', validDates ? 'false' : 'true');
            }
        };

        [daysInput, pickupInput, dropoffInput, whiteGloveCheck, chauffeurCheck, insuranceCheck, promoInput].forEach(el => {
            if (el) el.addEventListener('change', updateQuote);
        });
        updateQuote();
        document.getElementById('proceed-checkout-btn')?.addEventListener('click', (event) => {
            if (event.currentTarget.getAttribute('aria-disabled') === 'true') {
                event.preventDefault();
                alert('Please select a valid future pickup and return date/time.');
            }
        });
    }

    const inspForm = document.getElementById('inspection-settlement-form');
    if (inspForm) {
        const initialDeposit = parseFloat(inspForm.dataset.deposit || 150000);
        const feeInputs = inspForm.querySelectorAll('.deduction-input');
        const updateSettlement = () => {
            let deductions = 0;
            feeInputs.forEach(inp => {
                deductions += Math.max(0, parseFloat(inp.value || 0));
            });
            const refund = Math.max(0, initialDeposit - deductions);
            const fmt = (n) => '₹' + n.toLocaleString('en-IN');
            if (document.getElementById('out-deductions')) document.getElementById('out-deductions').textContent = fmt(deductions);
            if (document.getElementById('out-refund')) document.getElementById('out-refund').textContent = fmt(refund);
        };
        feeInputs.forEach(inp => inp.addEventListener('input', updateSettlement));
        updateSettlement();
    }
});
