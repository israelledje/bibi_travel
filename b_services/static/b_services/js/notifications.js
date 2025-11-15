class ServiceNotifications {
    constructor() {
        this.socket = null;
        this.container = document.getElementById('notifications-container');
        this.template = document.getElementById('notification-template');
        this.toasts = [];
        this.retryCount = 0;
        this.maxRetries = 5;
        this.retryDelay = 5000;
        this.connect();
    }

    connect() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const url = `${protocol}//${window.location.host}/ws/services/notifications/`;
        
        this.socket = new WebSocket(url);
        this.socket.onmessage = (event) => this.handleMessage(event);
        this.socket.onclose = () => this.handleDisconnect();
        this.socket.onerror = (error) => this.handleError(error);
    }

    handleMessage(event) {
        const data = JSON.parse(event.data);
        this.showNotification(data);
    }

    showNotification(data) {
        const template = this.template.content.cloneNode(true);
        const toast = template.querySelector('.toast');
        
        // Remplir le contenu
        toast.querySelector('.notification-title').textContent = data.title;
        toast.querySelector('.notification-message').textContent = data.message;
        toast.querySelector('.notification-time').textContent = new Date().toLocaleTimeString();

        // Ajouter des classes selon le type
        if (data.type) {
            toast.classList.add(`bg-${data.type}`);
            if (['success', 'danger', 'primary'].includes(data.type)) {
                toast.classList.add('text-white');
            }
        }

        // Ajouter au container
        this.container.appendChild(toast);

        // Initialiser le toast Bootstrap
        const bsToast = new bootstrap.Toast(toast, {
            autohide: true,
            delay: 5000
        });
        bsToast.show();

        // Nettoyer après la fermeture
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }

    handleDisconnect() {
        console.log('WebSocket déconnecté.');
        if (this.retryCount < this.maxRetries) {
            this.retryCount++;
            console.log(`Tentative de reconnexion ${this.retryCount}/${this.maxRetries}...`);
            setTimeout(() => this.connect(), this.retryDelay);
        } else {
            console.error('Nombre maximum de tentatives de reconnexion atteint.');
        }
    }

    handleError(error) {
        console.error('Erreur WebSocket:', error);
    }
}

// Initialiser les notifications quand le DOM est chargé
document.addEventListener('DOMContentLoaded', () => {
    window.serviceNotifications = new ServiceNotifications();
}); 