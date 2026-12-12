(() => {
    const INITIAL_STATE = {
        city_id: null,
        city_name: "Neo EcoCity",
        budget: 100000,
        population: 1000,
        total_buildings: 0,
        green_coverage: 30,
        pollution_level: 25,
        energy_production: 50,
        water_availability: 75,
        environment_score: 70,
        development_score: 40,
        selected_year: 2026,
        buildings: {},
        technologies: []
    };

    let state = JSON.parse(JSON.stringify(INITIAL_STATE));

    const clamp = (val, min = 0, max = 100) => Math.max(min, Math.min(max, Math.round(val)));

    const el = (id) => document.getElementById(id);

    function showToast(msg, isError = false) {
        const toast = el("statusToast");
        if (!toast) return;
        toast.textContent = msg;
        toast.style.color = isError ? "#ff4d6d" : "#00f5a0";
    }

    function recalculateScores() {
        const envRaw =
            (state.green_coverage * 0.35) +
            ((100 - state.pollution_level) * 0.35) +
            (state.energy_production * 0.15) +
            (state.water_availability * 0.15);
        state.environment_score = clamp(envRaw);

        const devRaw =
            25 +
            Math.min(40, state.total_buildings * 2.5) +
            (state.technologies.length * 6) +
            (state.environment_score * 0.15);
        state.development_score = clamp(devRaw);
    }

    function updateUI() {
        el("cityNameInput").value = state.city_name;
        el("yearBadge").textContent = `Year: ${state.selected_year}`;

        el("statPopulation").textContent = state.population.toLocaleString();
        el("statBudget").textContent = `$${state.budget.toLocaleString()}`;
        el("statBuildings").textContent = state.total_buildings;
        el("statGreen").textContent = `${state.green_coverage}%`;
        el("statPollution").textContent = `${state.pollution_level}%`;
        el("statDevScore").textContent = state.development_score;

        // Environment bars
        el("envPollutionVal").textContent = `${state.pollution_level}%`;
        el("envPollutionBar").style.width = `${state.pollution_level}%`;

        el("envGreenVal").textContent = `${state.green_coverage}%`;
        el("envGreenBar").style.width = `${state.green_coverage}%`;

        el("envEnergyVal").textContent = `${state.energy_production}%`;
        el("envEnergyBar").style.width = `${state.energy_production}%`;

        el("envWaterVal").textContent = `${state.water_availability}%`;
        el("envWaterBar").style.width = `${state.water_availability}%`;

        el("envScoreVal").textContent = `${state.environment_score} / 100`;
        el("envScoreBar").style.width = `${state.environment_score}%`;

        // Building counts
        document.querySelectorAll(".building-card").forEach((card) => {
            const key = card.dataset.key;
            const countSpan = el(`count-${key}`);
            if (countSpan) {
                countSpan.textContent = state.buildings[key] || 0;
            }
        });

        // Tech cards
        document.querySelectorAll(".tech-card").forEach((card) => {
            const key = card.dataset.key;
            const statusEl = el(`tech-status-${key}`);
            if (state.technologies.includes(key)) {
                card.classList.add("unlocked");
                if (statusEl) statusEl.textContent = "Unlocked";
            } else {
                card.classList.remove("unlocked");
                if (statusEl) statusEl.textContent = "Locked";
            }
        });

        // Year buttons
        document.querySelectorAll(".year-btn").forEach((btn) => {
            btn.classList.toggle("active", Number(btn.dataset.year) === state.selected_year);
        });

        updateTimeProjection(state.selected_year);
    }

    function addSkylineIcon(icon) {
        const skyline = el("citySkyline");
        const emptyMsg = skyline.querySelector(".empty-skyline");
        if (emptyMsg) emptyMsg.remove();

        const span = document.createElement("span");
        span.className = "skyline-item";
        span.textContent = icon;
        skyline.appendChild(span);
    }

    function rebuildSkyline() {
        const skyline = el("citySkyline");
        skyline.innerHTML = "";
        let hasAny = false;

        document.querySelectorAll(".building-card").forEach((card) => {
            const key = card.dataset.key;
            const icon = card.querySelector(".b-icon").textContent;
            const count = state.buildings[key] || 0;
            for (let i = 0; i < count; i++) {
                hasAny = true;
                addSkylineIcon(icon);
            }
        });

        if (!hasAny) {
            skyline.innerHTML = '<p class="empty-skyline">Construct buildings to see your futuristic city grow!</p>';
        }
    }

    function updateTimeProjection(year) {
        const decades = Math.max(0, (year - 2026) / 10);
        const growthFactor = 1 + decades * 0.18;
        const projPop = Math.round(state.population * growthFactor);
        const projBuildings = Math.round(state.total_buildings * (1 + decades * 0.12));
        const techBonus = state.technologies.length * 1.5;
        const projEnv = clamp(state.environment_score + (techBonus - decades * 1.2));

        el("timeProjection").innerHTML = `
            <strong>${year} Projection:</strong>
            Est. Population: <span class="neon-blue">${projPop.toLocaleString()}</span> |
            Est. Buildings: <span class="neon-purple">${projBuildings}</span> |
            Est. Env Score: <span class="neon-green">${projEnv}/100</span>
        `;
    }

    // Building click handlers
    document.querySelectorAll(".building-card").forEach((card) => {
        card.addEventListener("click", () => {
            const key = card.dataset.key;
            const name = card.dataset.name;
            const cost = Number(card.dataset.cost);
            const popBonus = Number(card.dataset.pop);
            const greenBonus = Number(card.dataset.green);
            const pollutionDelta = Number(card.dataset.pollution);
            const energyDelta = Number(card.dataset.energy);
            const waterDelta = Number(card.dataset.water);
            const icon = card.querySelector(".b-icon").textContent;

            if (state.budget < cost) {
                showToast(`Insufficient budget to build ${name}! Need $${cost.toLocaleString()}.`, true);
                return;
            }

            state.budget -= cost;
            state.population += popBonus;
            state.total_buildings += 1;
            state.buildings[key] = (state.buildings[key] || 0) + 1;

            state.green_coverage = clamp(state.green_coverage + greenBonus);
            state.pollution_level = clamp(state.pollution_level + pollutionDelta);
            state.energy_production = clamp(state.energy_production + energyDelta);
            state.water_availability = clamp(state.water_availability + waterDelta);

            recalculateScores();
            addSkylineIcon(icon);
            updateUI();
            showToast(`Built ${name} for $${cost.toLocaleString()}!`);
        });
    });

    // Future Technology click handlers
    document.querySelectorAll(".tech-card").forEach((card) => {
        card.addEventListener("click", () => {
            const key = card.dataset.key;
            const name = card.dataset.name;
            const cost = Number(card.dataset.cost);
            const effects = JSON.parse(card.dataset.effects || "{}");

            if (state.technologies.includes(key)) {
                showToast(`${name} is already unlocked!`);
                return;
            }
            if (state.budget < cost) {
                showToast(`Insufficient budget for ${name}! Need $${cost.toLocaleString()}.`, true);
                return;
            }

            state.budget -= cost;
            state.technologies.push(key);
            state.pollution_level = clamp(state.pollution_level + (effects.pollution || 0));
            state.energy_production = clamp(state.energy_production + (effects.energy || 0));
            state.water_availability = clamp(state.water_availability + (effects.water || 0));
            state.green_coverage = clamp(state.green_coverage + (effects.green || 0));

            recalculateScores();
            updateUI();
            showToast(`Unlocked ${name}!`);
        });
    });

    // Year buttons
    document.querySelectorAll(".year-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            state.selected_year = Number(btn.dataset.year);
            updateUI();
            showToast(`Simulated timeline set to ${state.selected_year}.`);
        });
    });

    // City name input
    el("cityNameInput").addEventListener("input", (e) => {
        state.city_name = e.target.value;
    });

    // Save City
    el("saveCityBtn").addEventListener("click", async () => {
        state.city_name = el("cityNameInput").value.trim() || "Neo EcoCity";
        try {
            const res = await fetch("/api/city/save", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    ...state,
                    action_summary: `Saved ${state.city_name} (${state.total_buildings} buildings, Year ${state.selected_year})`
                })
            });
            const data = await res.json();
            if (!res.ok) {
                showToast(data.error || "Failed to save city.", true);
                return;
            }
            state.city_id = data.city_id;
            showToast(data.message);
        } catch (err) {
            showToast("Network error while saving city.", true);
        }
    });

    // Load City
    const loadBtn = el("loadCityBtn");
    if (loadBtn) {
        loadBtn.addEventListener("click", async () => {
            const cityId = el("loadCitySelect").value;
            if (!cityId) {
                showToast("Please select a saved city to load.", true);
                return;
            }
            try {
                const res = await fetch(`/api/city/load/${cityId}`);
                const data = await res.json();
                if (!res.ok) {
                    showToast(data.error || "Failed to load city.", true);
                    return;
                }
                state = {
                    city_id: data.id,
                    city_name: data.city_name,
                    budget: data.budget,
                    population: data.population,
                    total_buildings: data.total_buildings,
                    green_coverage: data.green_coverage,
                    pollution_level: data.pollution_level,
                    energy_production: data.energy_production,
                    water_availability: data.water_availability,
                    environment_score: data.environment_score,
                    development_score: data.development_score,
                    selected_year: data.selected_year,
                    buildings: data.buildings || {},
                    technologies: data.technologies || []
                };
                rebuildSkyline();
                updateUI();
                showToast(`Loaded "${state.city_name}"!`);
            } catch (err) {
                showToast("Network error while loading city.", true);
            }
        });
    }

    // Reset City
    el("resetCityBtn").addEventListener("click", () => {
        if (!confirm("Reset your current city to starting values?")) return;
        state = JSON.parse(JSON.stringify(INITIAL_STATE));
        rebuildSkyline();
        updateUI();
        showToast("City reset to baseline.");
    });

    // Initial render
    recalculateScores();
    updateUI();
})();
