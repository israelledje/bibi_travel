document.addEventListener('DOMContentLoaded', function() {
    const servicesTrack = document.querySelector('.services-track');
    const serviceSlides = document.querySelectorAll('.service-slide');
    const prevButton = document.querySelector('.slider-nav.prev');
    const nextButton = document.querySelector('.slider-nav.next');
    
    if (!servicesTrack || serviceSlides.length === 0) return;

    let currentServiceIndex = 0;
    let servicesInterval;

    // Calculer le nombre de slides visibles en fonction de la largeur du conteneur
    function getVisibleSlides() {
        const containerWidth = servicesTrack.parentElement.offsetWidth;
        const slideWidth = serviceSlides[0].offsetWidth + 32; // Width + gap
        return Math.floor(containerWidth / slideWidth);
    }

    // Calculer l'index maximum en fonction des slides visibles
    function getMaxIndex() {
        const visibleSlides = getVisibleSlides();
        return Math.max(0, serviceSlides.length - visibleSlides);
    }

    function updateServicesSlider() {
        const slideWidth = serviceSlides[0].offsetWidth + 32; // Width + gap
        servicesTrack.style.transform = `translateX(-${currentServiceIndex * slideWidth}px)`;
    }

    function nextService() {
        const maxIndex = getMaxIndex();
        currentServiceIndex = currentServiceIndex >= maxIndex ? 0 : currentServiceIndex + 1;
        updateServicesSlider();
    }

    function prevService() {
        const maxIndex = getMaxIndex();
        currentServiceIndex = currentServiceIndex <= 0 ? maxIndex : currentServiceIndex - 1;
        updateServicesSlider();
    }

    function startServicesSlider() {
        stopServicesSlider(); // Arrêter l'intervalle existant si présent
        servicesInterval = setInterval(nextService, 3000);
    }

    function stopServicesSlider() {
        if (servicesInterval) {
            clearInterval(servicesInterval);
        }
    }

    // Event listeners
    prevButton.addEventListener('click', () => {
        prevService();
        stopServicesSlider();
        startServicesSlider();
    });

    nextButton.addEventListener('click', () => {
        nextService();
        stopServicesSlider();
        startServicesSlider();
    });

    // Pause au survol
    servicesTrack.addEventListener('mouseenter', stopServicesSlider);
    servicesTrack.addEventListener('mouseleave', startServicesSlider);

    // Gérer le redimensionnement
    let resizeTimeout;
    window.addEventListener('resize', () => {
        clearTimeout(resizeTimeout);
        resizeTimeout = setTimeout(() => {
            // Réinitialiser l'index si nécessaire
            const maxIndex = getMaxIndex();
            if (currentServiceIndex > maxIndex) {
                currentServiceIndex = maxIndex;
            }
            updateServicesSlider();
        }, 100);
    });

    // Démarrer le slider
    startServicesSlider();
}); 