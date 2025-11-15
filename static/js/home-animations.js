// Animations pour la page d'accueil
document.addEventListener('DOMContentLoaded', function() {
    // Intersection Observer pour les animations au scroll
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animated');
                // Ajouter une animation spécifique selon la classe
                if (entry.target.classList.contains('fade-in-on-scroll')) {
                    entry.target.style.animation = 'fadeIn 0.8s ease-out';
                } else if (entry.target.classList.contains('slide-in-left-on-scroll')) {
                    entry.target.style.animation = 'slideInLeft 0.8s ease-out';
                } else if (entry.target.classList.contains('slide-in-right-on-scroll')) {
                    entry.target.style.animation = 'slideInRight 0.8s ease-out';
                } else if (entry.target.classList.contains('scale-in-on-scroll')) {
                    entry.target.style.animation = 'scaleIn 0.6s ease-out';
                }
            }
        });
    }, observerOptions);

    // Observer tous les éléments avec la classe animate-on-scroll
    document.querySelectorAll('.animate-on-scroll').forEach(el => {
        observer.observe(el);
    });

    // Animation des cartes au chargement
    const cards = document.querySelectorAll('.package-card, .service-card, .usp-card');
    cards.forEach((card, index) => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(30px)';
        setTimeout(() => {
            card.style.transition = 'all 0.6s ease-out';
            card.style.opacity = '1';
            card.style.transform = 'translateY(0)';
        }, index * 100);
    });

    // Animation des statistiques avec Intersection Observer
    const statsObserver = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting && !entry.target.classList.contains('animated')) {
                entry.target.classList.add('animated');
                const stat = entry.target;
                const target = parseInt(stat.getAttribute('data-target') || stat.textContent.replace(/\D/g, ''));
                if (target) {
                    let current = 0;
                    const duration = 2000; // 2 secondes
                    const increment = target / (duration / 16); // 60fps
                    const timer = setInterval(() => {
                        current += increment;
                        if (current >= target) {
                            stat.textContent = stat.getAttribute('data-target');
                            clearInterval(timer);
                        } else {
                            stat.textContent = Math.floor(current);
                        }
                    }, 16);
                }
            }
        });
    }, { threshold: 0.5 });

    document.querySelectorAll('.stat-number').forEach(stat => {
        statsObserver.observe(stat);
    });

    // Animation du hero au chargement
    const heroContent = document.querySelector('.hero-intro');
    if (heroContent) {
        heroContent.style.opacity = '0';
        heroContent.style.transform = 'translateY(30px)';
        setTimeout(() => {
            heroContent.style.transition = 'all 1s ease-out';
            heroContent.style.opacity = '1';
            heroContent.style.transform = 'translateY(0)';
        }, 300);
    }
});

