"""
Module de chargement et gestion de la configuration
Lit le fichier config.ini et fournit un accès facile aux paramètres
"""

import configparser
import os
from pathlib import Path
from datetime import datetime

class Config:
    """
    Classe de gestion de la configuration du système PACS008
    """
    
    def __init__(self, config_file=None):
        """
        Initialise la configuration
        
        Args:
            config_file: Chemin vers le fichier config.ini
                        Si None, cherche dans ../config/config.ini
        """
        self.config = configparser.ConfigParser()
        
        # Déterminer le chemin du fichier de config
        if config_file is None:
            base_dir = Path(__file__).parent.parent
            config_file = base_dir / "config" / "config.ini"
        
        self.config_file = Path(config_file)
        
        # Charger la configuration
        if not self.config_file.exists():
            raise FileNotFoundError(f"Fichier de configuration introuvable: {self.config_file}")
        
        self.config.read(self.config_file, encoding='utf-8')
        
        # Définir le dossier de base
        self.base_dir = self.config_file.parent.parent
        
        # Initialiser les chemins
        self._init_paths()
    
    def _init_paths(self):
        """
        Initialise et crée les dossiers nécessaires
        """
        paths = ['input_dir', 'output_dir', 'logs_dir', 'archive_dir']
        
        for path_key in paths:
            path_value = self.get('PATHS', path_key)
            full_path = self.base_dir / path_value
            full_path.mkdir(parents=True, exist_ok=True)
        
        # Créer le dossier rejected si nécessaire
        if self.get_bool('VALIDATION', 'reject_invalid_files'):
            rejected_dir = self.base_dir / self.get('VALIDATION', 'rejected_dir')
            rejected_dir.mkdir(parents=True, exist_ok=True)
    
    def get(self, section, option, fallback=None):
        """
        Récupère une valeur de configuration
        
        Args:
            section: Section du fichier ini
            option: Nom de l'option
            fallback: Valeur par défaut si non trouvée
        
        Returns:
            Valeur de configuration (string)
        """
        try:
            return self.config.get(section, option)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def get_bool(self, section, option, fallback=False):
        """
        Récupère une valeur booléenne
        
        Args:
            section: Section du fichier ini
            option: Nom de l'option
            fallback: Valeur par défaut si non trouvée
        
        Returns:
            Valeur booléenne
        """
        try:
            return self.config.getboolean(section, option)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def get_int(self, section, option, fallback=0):
        """
        Récupère une valeur entière
        
        Args:
            section: Section du fichier ini
            option: Nom de l'option
            fallback: Valeur par défaut si non trouvée
        
        Returns:
            Valeur entière
        """
        try:
            return self.config.getint(section, option)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def get_float(self, section, option, fallback=0.0):
        """
        Récupère une valeur décimale
        
        Args:
            section: Section du fichier ini
            option: Nom de l'option
            fallback: Valeur par défaut si non trouvée
        
        Returns:
            Valeur décimale
        """
        try:
            return self.config.getfloat(section, option)
        except (configparser.NoSectionError, configparser.NoOptionError):
            return fallback
    
    def get_list(self, section, option, fallback=None, separator=','):
        """
        Récupère une liste de valeurs
        
        Args:
            section: Section du fichier ini
            option: Nom de l'option
            fallback: Valeur par défaut si non trouvée
            separator: Séparateur de liste (par défaut: virgule)
        
        Returns:
            Liste de valeurs (strings)
        """
        value = self.get(section, option)
        if value is None:
            return fallback if fallback is not None else []
        
        return [item.strip() for item in value.split(separator) if item.strip()]
    
    def get_path(self, section, option, create=False):
        """
        Récupère un chemin de fichier/dossier
        
        Args:
            section: Section du fichier ini
            option: Nom de l'option
            create: Créer le dossier s'il n'existe pas
        
        Returns:
            Path object
        """
        path_str = self.get(section, option)
        if path_str is None:
            return None
        
        # Chemin relatif au dossier de base
        full_path = self.base_dir / path_str
        
        if create and not full_path.exists():
            full_path.mkdir(parents=True, exist_ok=True)
        
        return full_path
    
    def get_dated_path(self, section, option, date=None):
        """
        Récupère un chemin avec sous-dossier daté
        
        Args:
            section: Section du fichier ini
            option: Nom de l'option
            date: Date à utiliser (datetime), par défaut aujourd'hui
        
        Returns:
            Path object avec sous-dossier daté
        """
        base_path = self.get_path(section, option)
        
        if self.get_bool('PATHS', 'use_date_subfolders'):
            if date is None:
                date = datetime.now()
            
            date_format = self.get('PATHS', 'date_format', '%Y%m%d')
            date_str = date.strftime(date_format)
            
            dated_path = base_path / date_str
            dated_path.mkdir(parents=True, exist_ok=True)
            
            return dated_path
        
        return base_path
    
    # === Méthodes d'accès rapide aux paramètres courants ===
    
    @property
    def input_dir(self):
        """Dossier input"""
        return self.get_path('PATHS', 'input_dir')
    
    @property
    def output_dir(self):
        """Dossier output"""
        return self.get_path('PATHS', 'output_dir')
    
    @property
    def logs_dir(self):
        """Dossier logs"""
        return self.get_path('PATHS', 'logs_dir')
    
    @property
    def archive_dir(self):
        """Dossier archive (avec date si configuré)"""
        return self.get_dated_path('PATHS', 'archive_dir')
    
    @property
    def xml_namespace(self):
        """Namespace XML"""
        prefix = self.get('XML', 'namespace_prefix', 'pacs')
        uri = self.get('XML', 'namespace_uri')
        return {prefix: uri}
    
    @property
    def na_value(self):
        """Valeur N/A"""
        return self.get('XML', 'na_value', 'N/A')
    
    @property
    def log_level(self):
        """Niveau de log"""
        return self.get('LOGGING', 'log_level', 'INFO')
    
    @property
    def log_format(self):
        """Format des logs"""
        return self.get('LOGGING', 'log_format', '%(asctime)s - %(levelname)s - %(message)s')
    
    @property
    def log_filename(self):
        """Nom du fichier de log avec date"""
        template = self.get('LOGGING', 'log_filename', 'pacs008_%DATE%.log')
        today = datetime.now().strftime('%Y%m%d')
        return template.replace('%DATE%', today)
    
    @property
    def continue_on_error(self):
        """Continuer en cas d'erreur"""
        return self.get_bool('PROCESSING', 'continue_on_error', True)
    
    @property
    def archive_after_processing(self):
        """Archiver après traitement"""
        return self.get_bool('PROCESSING', 'archive_after_processing', True)
    
    @property
    def mandatory_fields(self):
        """Liste des champs obligatoires"""
        return self.get_list('VALIDATION', 'mandatory_fields')
    
    @property
    def test_mode(self):
        """Mode test actif"""
        return self.get_bool('ADVANCED', 'test_mode', False)
    
    def mask_sensitive_value(self, value, field_name=None):
        """
        Masque une valeur sensible si configuré
        
        Args:
            value: Valeur à masquer
            field_name: Nom du champ (optionnel)
        
        Returns:
            Valeur masquée ou originale
        """
        if not self.get_bool('SECURITY', 'mask_sensitive_data'):
            return value
        
        # Vérifier si le champ est dans la liste des champs sensibles
        sensitive_fields = self.get_list('SECURITY', 'sensitive_fields')
        if field_name and field_name not in sensitive_fields:
            return value
        
        if not value or value == self.na_value:
            return value
        
        mask_char = self.get('SECURITY', 'mask_character', '*')
        visible_chars = self.get_int('SECURITY', 'visible_chars', 4)
        
        value_str = str(value)
        if len(value_str) <= visible_chars * 2:
            return mask_char * len(value_str)
        
        masked = (
            value_str[:visible_chars] +
            mask_char * (len(value_str) - visible_chars * 2) +
            value_str[-visible_chars:]
        )
        
        return masked
    
    def reload(self):
        """
        Recharge le fichier de configuration
        """
        self.config.read(self.config_file, encoding='utf-8')
        self._init_paths()
    
    def __repr__(self):
        return f"Config(file='{self.config_file}')"


# === Fonction d'accès global à la configuration ===

_global_config = None

def get_config(config_file=None):
    """
    Récupère l'instance globale de configuration
    
    Args:
        config_file: Chemin vers le fichier config.ini (optionnel)
    
    Returns:
        Instance de Config
    """
    global _global_config
    
    if _global_config is None:
        _global_config = Config(config_file)
    
    return _global_config


# === Exemple d'utilisation ===

if __name__ == "__main__":
    # Charger la configuration
    config = get_config()
    
    print("=== Configuration chargée ===")
    print(f"Fichier: {config.config_file}")
    print(f"\nDossier input: {config.input_dir}")
    print(f"Dossier output: {config.output_dir}")
    print(f"Dossier logs: {config.logs_dir}")
    print(f"Dossier archive: {config.archive_dir}")
    print(f"\nNamespace XML: {config.xml_namespace}")
    print(f"Valeur N/A: {config.na_value}")
    print(f"Niveau de log: {config.log_level}")
    print(f"Fichier de log: {config.log_filename}")
    print(f"\nMode test: {config.test_mode}")
    print(f"Continuer en cas d'erreur: {config.continue_on_error}")
    print(f"Archiver après traitement: {config.archive_after_processing}")
    print(f"\nChamps obligatoires: {config.mandatory_fields}")
    
    # Test du masquage de données sensibles
    print(f"\nTest masquage:")
    print(f"IBAN original: GB29NWBK60161331926819")
    print(f"IBAN masqué: {config.mask_sensitive_value('GB29NWBK60161331926819', 'DbtrAcct')}")