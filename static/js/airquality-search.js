const apiKey = "2bb7c68f-2462-4ff2-ab64-45a90267f445";

const countrySelect = document.getElementById("country-select");
const stateSelect = document.getElementById("state-select");
const citySelect = document.getElementById("city-select");
const loader = document.getElementById("loader");
const userInformation = document.getElementById("user-information");
const emojiLogo = document.getElementById("emoji");

const pollutionScale = [
  { text: "Bonne", color: "#009966", emoji: "/static/ressources/happy.svg", scale: [0, 50] },
  { text: "Modérée", color: "#ffde33", emoji: "/static/ressources/neutral.svg", scale: [51, 100] },
  { text: "Malsaine pour les sensibles", color: "#ff9933", emoji: "/static/ressources/sad.svg", scale: [101, 150] },
  { text: "Malsaine", color: "#cc0033", emoji: "/static/ressources/mask.svg", scale: [151, 200] },
  { text: "Très malsaine", color: "#660099", emoji: "/static/ressources/mask.svg", scale: [201, 300] },
  { text: "Dangereuse", color: "#7e0023", emoji: "/static/ressources/skull.svg", scale: [301, 500] }
];

async function loadCountries() {
  const res = await fetch(`http://api.airvisual.com/v2/countries?key=${apiKey}`);
  const data = await res.json();

  if (data.status !== "success") {
    console.error("Erreur lors du chargement des pays :", data);
    alert("Impossible de charger la liste des pays. Veuillez réessayer plus tard.");
    return;
  }

  data.data.forEach(c => {
    const opt = document.createElement("option");
    opt.value = c.country;
    opt.textContent = c.country;
    countrySelect.appendChild(opt);
  });
}


countrySelect.addEventListener("change", async () => {
  const country = countrySelect.value;
  stateSelect.innerHTML = `<option value="">Choisir un état</option>`;
  citySelect.innerHTML = `<option value="">Choisir une ville</option>`;
  stateSelect.disabled = true;
  citySelect.disabled = true;

  if (!country) return;

  const res = await fetch(`http://api.airvisual.com/v2/states?country=${country}&key=${apiKey}`);
  const data = await res.json();

  data.data.forEach(s => {
    const opt = document.createElement("option");
    opt.value = s.state;
    opt.textContent = s.state;
    stateSelect.appendChild(opt);
  });
  stateSelect.disabled = false;
});

stateSelect.addEventListener("change", async () => {
  const country = countrySelect.value;
  const state = stateSelect.value;
  citySelect.innerHTML = `<option value="">Choisir une ville</option>`;
  citySelect.disabled = true;

  if (!country || !state) return;

  const res = await fetch(`http://api.airvisual.com/v2/cities?state=${state}&country=${country}&key=${apiKey}`);
  const data = await res.json();

  data.data.forEach(c => {
    const opt = document.createElement("option");
    opt.value = c.city;
    opt.textContent = c.city;
    citySelect.appendChild(opt);
  });
  citySelect.disabled = false;
});

async function searchCity() {
  const city = citySelect.value;
  const state = stateSelect.value;
  const country = countrySelect.value;

  if (!city || !state || !country) {
    alert("Veuillez sélectionner un pays, un état et une ville.");
    return;
  }

  loader.classList.add("active");
  emojiLogo.src = "/static/ressources/biodegradable.svg";
  userInformation.textContent = "Recherche en cours...";

  const url = `http://api.airvisual.com/v2/city?city=${city}&state=${state}&country=${country}&key=${apiKey}`;

  try {
    const response = await fetch(url);

    if (!response.ok) {
      throw new Error(`Erreur ${response.status} : ${response.statusText}`);
    }

    const data = await response.json();
    const aqi = data.data.current.pollution.aqius;

    const sortedData = {
      city: data.data.city,
      aqi,
      ...pollutionScale.find(obj => aqi >= obj.scale[0] && aqi <= obj.scale[1])
    };

    populateUI(sortedData);

    // Envoi des données au backend pour stockage
    await saveSearchData(country, state, city, aqi, sortedData.text);

  } catch (error) {
    loader.classList.remove("active");
    emojiLogo.src = "/static/ressources/browser.svg";
    userInformation.textContent = `Erreur : ${error.message}`;
  }
}

function populateUI({ city, aqi, text, color, emoji }) {
  loader.classList.remove("active");
  emojiLogo.src = emoji;
  userInformation.innerHTML = `
    <strong>${city}</strong><br/>
    Qualité de l'air (AQI US) : <strong style="color: ${color}">${aqi}</strong><br/>
    Niveau : <strong>${text}</strong>
  `;
}

async function saveSearchData(country, state, city, aqi, niveau) {
  const data = {
    pays: country,
    etat: state,
    ville: city,
    aqi: aqi,
    niveau: niveau
  };

  const response = await fetch('/api/save-air-quality-search/', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    console.error("Erreur lors de l'enregistrement des données : ", response.statusText);
  }
}

// Charger la liste des pays au démarrage
loadCountries();
