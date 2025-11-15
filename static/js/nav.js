document.addEventListener('DOMContentLoaded', function() {
    const menuToggle = document.querySelector('.menu-toggle');
    const navLinks = document.querySelector('.nav-links');
    const mainHeader = document.querySelector('.main-header');
    
    // Vérifier si les éléments existent avant de les utiliser
    if (!menuToggle || !navLinks || !mainHeader) {
        return; // Sortir si les éléments n'existent pas
    }
    
    // Fonction pour fermer le menu
    function closeMenu() {
        navLinks.classList.remove('active');
        const icon = menuToggle.querySelector('i');
        if (icon) {
            icon.classList.remove('fa-times');
            icon.classList.add('fa-bars');
        }
    }
    
    // Gestionnaire pour le bouton menu
    menuToggle.addEventListener('click', function() {
        navLinks.classList.toggle('active');
        
        // Change l'icône du bouton
        const icon = this.querySelector('i');
        if (navLinks.classList.contains('active')) {
            icon.classList.remove('fa-bars');
            icon.classList.add('fa-times');
        } else {
            icon.classList.remove('fa-times');
            icon.classList.add('fa-bars');
        }
    });
    
    // Ferme le menu quand on clique en dehors
    document.addEventListener('click', function(event) {
        const isClickInside = mainHeader.contains(event.target);
        
        if (!isClickInside && navLinks.classList.contains('active')) {
            closeMenu();
        }
    });
    
    // Ferme le menu quand on clique sur un lien
    navLinks.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', () => {
            closeMenu();
        });
    });
    
    // Ferme le menu quand on redimensionne la fenêtre
    window.addEventListener('resize', () => {
        if (window.innerWidth > 768) {
            closeMenu();
        }
    });
}); 