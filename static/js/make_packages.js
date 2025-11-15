document.addEventListener('DOMContentLoaded', function() {
    const track = document.querySelector('.services-track');
    const slides = document.querySelectorAll('.service-slide');
    const prevButton = document.querySelector('.slider-nav.prev');
    const nextButton = document.querySelector('.slider-nav.next');
    
    let currentIndex = 0;
    let interval;

    function updateSlider() {
        const slideWidth = slides[0].offsetWidth + 32; // Width + margins
        track.style.transform = `translateX(-${currentIndex * slideWidth}px)`;
    }

    function nextSlide() {
        currentIndex = (currentIndex + 1) % (slides.length - 3);
        updateSlider();
    }

    function prevSlide() {
        currentIndex = (currentIndex - 1 + (slides.length - 3)) % (slides.length - 3);
        updateSlider();
    }

    // Auto-slide
    function startAutoSlide() {
        interval = setInterval(nextSlide, 4000);
    }

    function stopAutoSlide() {
        clearInterval(interval);
    }

    // Event listeners
    prevButton.addEventListener('click', () => {
        prevSlide();
        stopAutoSlide();
        startAutoSlide();
    });

    nextButton.addEventListener('click', () => {
        nextSlide();
        stopAutoSlide();
        startAutoSlide();
    });

    // Pause on hover
    track.addEventListener('mouseenter', stopAutoSlide);
    track.addEventListener('mouseleave', startAutoSlide);

    // Start auto-slide
    startAutoSlide();
});

// Ajouter à la fin du fichier
document.addEventListener('DOMContentLoaded', function() {
    // Gestion des champs de promotion
    const hasPromotionCheckbox = document.querySelector('#id_has_promotion');
    const promotionFields = document.querySelectorAll('.promotion-fields');
    const promotionPrice = document.querySelector('#id_promotion_price');
    const promotionText = document.querySelector('#id_promotion_text');

    function togglePromotionFields() {
        const isChecked = hasPromotionCheckbox.checked;
        promotionFields.forEach(field => {
            field.style.display = isChecked ? 'block' : 'none';
        });
        
        if (!isChecked) {
            promotionPrice.value = '';
            promotionText.value = '';
        }
    }

    if (hasPromotionCheckbox) {
        togglePromotionFields(); // État initial
        hasPromotionCheckbox.addEventListener('change', togglePromotionFields);
    }
});
