const translations = {
    fr: {
        success: 'Succès',
        error: 'Erreur',
        confirmDelete: 'Êtes-vous sûr de vouloir supprimer ?',
    },
    en: {
        success: 'Success',
        error: 'Error',
        confirmDelete: 'Are you sure you want to delete?',
    }
};

function getTranslation(key) {
    const currentLang = document.documentElement.lang || 'fr';
    const lang = currentLang.split('-')[0];
    return translations[lang]?.[key] || translations['fr'][key] || key;
} 