document.addEventListener('DOMContentLoaded', function() {
    // Variables globales
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;
    const profileForm = document.getElementById('profileForm');
    const profilePictureInput = document.getElementById('profile_picture');
    const uploadZone = document.getElementById('uploadZone');
    const avatarModal = document.getElementById('avatarModal');
    const confirmAvatarButton = document.getElementById('confirmAvatar');

    let selectedAvatar = null;
    let selectedFile = null;

    // Gestion des sections
    const sectionButtons = document.querySelectorAll('.profile-sections-nav .btn');
    const sections = document.querySelectorAll('.profile-section');

    // Gestion des onglets de section
    sectionButtons.forEach(button => {
        button.addEventListener('click', function() {
            const sectionId = this.dataset.section;
            console.log('Section clicked:', sectionId);
            
            sectionButtons.forEach(btn => btn.classList.remove('active'));
            sections.forEach(section => section.classList.remove('active'));
            
            this.classList.add('active');
            const targetSection = document.getElementById(sectionId);
            if (targetSection) {
                targetSection.classList.add('active');
            }
        });
    });

    // Gestion du modal
    window.openAvatarModal = function() {
        avatarModal.style.display = 'block';
        // Réinitialiser les sélections
        selectedAvatar = null;
        selectedFile = null;
        confirmAvatarButton.disabled = true;
        document.querySelectorAll('.avatar-choice-container').forEach(container => {
            container.classList.remove('selected');
        });
        document.getElementById('preview-container').classList.add('hidden');
    };

    window.closeAvatarModal = function() {
        avatarModal.style.display = 'none';
    };

    // Fermer le modal en cliquant en dehors
    window.onclick = function(event) {
        if (event.target === avatarModal) {
            closeAvatarModal();
        }
    };

    // Fonction pour prévisualiser un avatar
    window.previewAvatar = function(imgElement, avatarName) {
        // Retirer la sélection précédente
        document.querySelectorAll('.avatar-choice-container').forEach(container => {
            container.classList.remove('selected');
        });
        
        // Sélectionner le nouvel avatar
        imgElement.parentElement.classList.add('selected');
        selectedAvatar = avatarName;
        selectedFile = null;
        
        // Masquer l'aperçu de l'upload si présent
        document.getElementById('preview-container').classList.add('hidden');
        
        // Activer le bouton de confirmation
        confirmAvatarButton.disabled = false;
    };

    // Gestion du drag & drop
    if (uploadZone) {
        uploadZone.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadZone.classList.add('dragover');
        });

        uploadZone.addEventListener('dragleave', () => {
            uploadZone.classList.remove('dragover');
        });

        uploadZone.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadZone.classList.remove('dragover');
            
            const file = e.dataTransfer.files[0];
            if (file && file.type.startsWith('image/')) {
                handleImageUpload(file);
            }
        });
    }

    // Gestion de l'upload d'image
    if (profilePictureInput) {
        profilePictureInput.addEventListener('change', function(e) {
            if (this.files && this.files[0]) {
                handleImageUpload(this.files[0]);
            }
        });
    }

    function handleImageUpload(file) {
        if (!file.type.startsWith('image/')) {
            showNotification('error', 'Le fichier doit être une image');
            return;
        }

        if (file.size > 1048576) { // 1MB
            showNotification('error', 'L\'image ne doit pas dépasser 1MB');
            return;
        }

        // Afficher l'aperçu
        const reader = new FileReader();
        reader.onload = function(e) {
            document.getElementById('image-preview').src = e.target.result;
            document.getElementById('preview-container').classList.remove('hidden');
            selectedFile = file;
            selectedAvatar = null;
            
            // Retirer les sélections d'avatars
            document.querySelectorAll('.avatar-choice-container').forEach(container => {
                container.classList.remove('selected');
            });
            
            // Activer le bouton de confirmation
            confirmAvatarButton.disabled = false;
        };
        reader.readAsDataURL(file);
    }

    window.cancelUpload = function() {
        document.getElementById('preview-container').classList.add('hidden');
        profilePictureInput.value = '';
        selectedFile = null;
        confirmAvatarButton.disabled = true;
    };

    // Gestionnaire pour le bouton de confirmation
    confirmAvatarButton.addEventListener('click', function() {
        if (selectedAvatar) {
            // Envoyer l'avatar prédéfini
            const formData = new FormData();
            formData.append('avatar_name', selectedAvatar);
            formData.append('csrfmiddlewaretoken', csrfToken);

            // Récupérer l'URL depuis l'attribut data
            const profileContainer = document.querySelector('.profile-container');
            let selectAvatarUrl = profileContainer?.dataset.selectAvatarUrl;
            
            // Si l'URL n'est pas trouvée, construire l'URL avec le préfixe de langue actuel
            if (!selectAvatarUrl) {
                const currentPath = window.location.pathname;
                // Extraire le préfixe de langue (ex: /fr/ ou /en/)
                const langMatch = currentPath.match(/^\/(fr|en)\//);
                const langPrefix = langMatch ? langMatch[0] : '/fr/';
                selectAvatarUrl = langPrefix + 'users/profile/select-avatar/';
            }
            
            fetch(selectAvatarUrl, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': csrfToken
                },
                credentials: 'same-origin'
            })
            .then(response => {
                if (!response.ok) {
                    // Si la réponse n'est pas OK, essayer de parser le JSON d'erreur
                    return response.json().then(data => {
                        throw new Error(data.message || 'Une erreur est survenue');
                    }).catch(() => {
                        throw new Error(`Erreur ${response.status}: ${response.statusText}`);
                    });
                }
                return response.json();
            })
            .then(data => {
                if (data.status === 'success') {
                    document.querySelector('.profile-picture').src = data.avatar_url;
                    closeAvatarModal();
                    showNotification('success', data.message);
                } else {
                    showNotification('error', data.message || 'Une erreur est survenue');
                }
            })
            .catch(error => {
                console.error('Erreur:', error);
                showNotification('error', error.message || 'Une erreur est survenue');
            });
        } else if (selectedFile) {
            processAndUploadImage(selectedFile);
        }
    });

    function processAndUploadImage(file) {
        const img = new Image();
        img.onload = function() {
            const canvas = document.createElement('canvas');
            const maxSize = 150;
            let width = img.width;
            let height = img.height;
            
            if (width > height) {
                if (width > maxSize) {
                    height *= maxSize / width;
                    width = maxSize;
                }
            } else {
                if (height > maxSize) {
                    width *= maxSize / height;
                    height = maxSize;
                }
            }

            canvas.width = maxSize;
            canvas.height = maxSize;
            const ctx = canvas.getContext('2d');
            
            ctx.beginPath();
            ctx.arc(maxSize/2, maxSize/2, maxSize/2, 0, Math.PI * 2);
            ctx.clip();
            
            ctx.drawImage(img, (maxSize-width)/2, (maxSize-height)/2, width, height);
            
            canvas.toBlob(function(blob) {
                const formData = new FormData();
                formData.append('profile_picture', blob, file.name);
                formData.append('csrfmiddlewaretoken', csrfToken);

                uploadProfilePicture(formData);
            }, 'image/jpeg', 0.8);
        };
        img.src = URL.createObjectURL(file);
    }

    function uploadProfilePicture(formData) {
        fetch('/users/profile/', {
            method: 'POST',
            body: formData,
            headers: {
                'X-Requested-With': 'XMLHttpRequest'
            }
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                document.querySelector('.profile-picture').src = data.profile_picture_url;
                closeAvatarModal();
                showNotification('success', data.message);
            } else {
                showNotification('error', data.errors);
            }
        })
        .catch(error => {
            console.error('Erreur:', error);
            showNotification('error', 'Une erreur est survenue lors de la mise à jour de la photo');
        });
    }

    function showNotification(type, message) {
        const notificationContainer = document.createElement('div');
        notificationContainer.className = `alert alert-${type} fade-out`;
        notificationContainer.textContent = typeof message === 'string' ? 
            message : 
            Object.values(message).join(', ');
        
        const title = type === 'success' ? getTranslation('success') : getTranslation('error');
        notificationContainer.setAttribute('aria-label', title);
        
        const messagesContainer = document.querySelector('.messages');
        if (messagesContainer) {
            messagesContainer.appendChild(notificationContainer);

            setTimeout(() => {
                notificationContainer.style.opacity = '0';
                setTimeout(() => {
                    notificationContainer.remove();
                }, 500);
            }, 5000);
        }
    }
});
