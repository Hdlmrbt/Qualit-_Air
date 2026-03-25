const pollutionScale = [
  {
    scale: [0, 50],
    quality: "Bon",
    src: "happy",
    background: "linear-gradient(to right, #45B649, #DCE35B)",
  },
  {
    scale: [51, 100],
    quality: "Modéré",
    src: "thinking",
    background: "linear-gradient(to right, #F3F9A7, #CAC531)",
  },
  {
    scale: [101, 150],
    quality: "Mauvais pour les sensibles",
    src: "unhealthy",
    background: "linear-gradient(to right, #F16529, #E44D26)",
  },
  {
    scale: [151, 200],
    quality: "Mauvais",
    src: "bad",
    background: "linear-gradient(to right, #ef473a, #cb2d3e)",
  },
  {
    scale: [201, 300],
    quality: "Très mauvais",
    src: "mask",
    background: "linear-gradient(to right, #8E54E9, #4776E6)",
  },
  {
    scale: [301, 500],
    quality: "Dangereux",
    src: "terrible",
    background: "linear-gradient(to right, #7a2828, #a73737)",
  },
];

const loader = document.querySelector(".loader");
const emojiLogo = document.querySelector(".emoji-logo");
const userInformation = document.querySelector(".user-information");
const cityName = document.querySelector(".city-name");
const pollutionInfo = document.querySelector(".pollution-info");
const pollutionValue = document.querySelector(".pollution-value");
const backgroundLayer = document.querySelector(".background-layer");
const locationPointer = document.querySelector(".location-pointer");

// Fonction pour obtenir les données de pollution par géolocalisation
async function getPollutionData() {
  loader.classList.add("active");
  try {
    const response = await fetch("https://api.airvisual.com/v2/nearest_city?key=2bb7c68f-2462-4ff2-ab64-45a90267f445");
    if (!response.ok) {
      throw new Error(`Erreur ${response.status}, ${response.statusText}`);
    }
    const responseData = await response.json();
    const aqi = responseData.data.current.pollution.aqius;
    const sortedData = {
      city: responseData.data.city,
      aqi,
      ...pollutionScale.find(obj => aqi >= obj.scale[0] && aqi <= obj.scale[1])
    };
    populateUI(sortedData);
  } catch (error) {
    loader.classList.remove("active");
    emojiLogo.src = "./ressources/browser.svg";
    userInformation.textContent = error.message;
  }
}

// Fonction pour mettre à jour l'interface utilisateur
function populateUI(data) {
  emojiLogo.src = `ressources/${data.src}.svg`;
  userInformation.textContent = `Voici la situation à ${data.city}.`;
  cityName.textContent = data.city;
  pollutionInfo.textContent = `${data.quality}`;
  pollutionValue.textContent = `${data.aqi}`;
  backgroundLayer.style.backgroundImage = data.background;
  loader.classList.remove("active");
  pointerPlacement(data.aqi);
}

// Fonction pour positionner le pointeur sur l'échelle
function pointerPlacement(AQIValue) {
  const parentWidth = locationPointer.parentElement.scrollWidth;
  locationPointer.style.transform = `translateX(${(AQIValue / 500) * parentWidth}px) rotate(180deg)`;
}

// Initialisation avec la géolocalisation
getPollutionData();
