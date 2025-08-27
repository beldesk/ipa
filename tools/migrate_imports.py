#!/usr/bin/env python3
"""
Import Path Migration Script
Automatically updates import statements to reflect the new project structure
"""

import os
import re
from pathlib import Path


class ImportMigrator:
    """Handles migration of import paths from old to new structure"""
    
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.mapping = {
            # Core modules
            'from app.agents': 'from src.core.agents',
            'from app.services.orchestrator': 'from src.core.orchestration.orchestrator',
            'from app.services.llamaindex_orchestrator': 'from src.core.ai.llamaindex_orchestrator',
            'from app.mcp_servers': 'from src.core.protocols.mcp',
            
            # Infrastructure modules
            'from app.config': 'from src.infrastructure.config',
            'from app.models': 'from src.infrastructure.database.models',
            'from app.services.metrics_collector': 'from src.infrastructure.monitoring.metrics_collector',
            
            # Interface modules
            'from app.api': 'from src.interfaces.api',
            
            # Shared modules
            'from app.utils': 'from src.shared.utils',
            
            # Import statements
            'import app.agents': 'import src.core.agents',
            'import app.services.orchestrator': 'import src.core.orchestration.orchestrator',
            'import app.services.llamaindex_orchestrator': 'import src.core.ai.llamaindex_orchestrator',
            'import app.mcp_servers': 'import src.core.protocols.mcp',
            'import app.config': 'import src.infrastructure.config',
            'import app.models': 'import src.infrastructure.database.models',
            'import app.services.metrics_collector': 'import src.infrastructure.monitoring.metrics_collector',
            'import app.api': 'import src.interfaces.api',
            'import app.utils': 'import src.shared.utils',
        }
        
        # Specific email template imports
        self.email_template_mapping = {
            'from app.agents.notification.templates': 'from src.infrastructure.notifications.templates',
            'from app.agents.notification.email_service': 'from src.infrastructure.notifications.email_service',
            'import app.agents.notification.templates': 'import src.infrastructure.notifications.templates',
            'import app.agents.notification.email_service': 'import src.infrastructure.notifications.email_service',
        }
        
        # Combine mappings
        self.all_mappings = {**self.mapping, **self.email_template_mapping}
    
    def update_file(self, file_path: Path) -> bool:
        """Update imports in a single file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            original_content = content
            
            # Apply all mappings
            for old_import, new_import in self.all_mappings.items():
                content = content.replace(old_import, new_import)
            
            # Check if any changes were made
            if content != original_content:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                return True
                
        except Exception as e:
            print(f"Error updating {file_path}: {e}")
            return False
        
        return False
    
    def migrate_directory(self, directory: Path, exclude_dirs: set = None) -> dict:
        """Migrate all Python files in a directory"""
        if exclude_dirs is None:
            exclude_dirs = {'__pycache__', '.git', 'venv', 'env', '.pytest_cache'}
        
        results = {
            'updated': [],
            'skipped': [],
            'errors': []
        }
        
        for root, dirs, files in os.walk(directory):
            # Remove excluded directories
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            
            root_path = Path(root)
            
            for file in files:
                if file.endswith('.py'):
                    file_path = root_path / file
                    
                    try:
                        if self.update_file(file_path):
                            results['updated'].append(str(file_path))
                            print(f"✅ Updated: {file_path}")
                        else:
                            results['skipped'].append(str(file_path))
                    except Exception as e:
                        results['errors'].append((str(file_path), str(e)))
                        print(f"❌ Error: {file_path} - {e}")
        
        return results
    
    def migrate_project(self) -> dict:
        """Migrate the entire project"""
        print("🔄 Starting import path migration...")
        
        # Directories to migrate
        directories_to_migrate = [
            self.project_root / 'src',
            self.project_root / 'tests',
        ]
        
        all_results = {
            'updated': [],
            'skipped': [],
            'errors': []
        }
        
        for directory in directories_to_migrate:
            if directory.exists():
                print(f"\n📁 Migrating directory: {directory}")
                results = self.migrate_directory(directory)
                
                # Combine results
                all_results['updated'].extend(results['updated'])
                all_results['skipped'].extend(results['skipped'])
                all_results['errors'].extend(results['errors'])
            else:
                print(f"⚠️ Directory not found: {directory}")
        
        # Print summary
        print(f"\n📊 Migration Summary:")
        print(f"✅ Updated files: {len(all_results['updated'])}")
        print(f"⏭️ Skipped files: {len(all_results['skipped'])}")
        print(f"❌ Error files: {len(all_results['errors'])}")
        
        if all_results['errors']:
            print(f"\n🚨 Errors encountered:")
            for file_path, error in all_results['errors']:
                print(f"  - {file_path}: {error}")
        
        return all_results


def main():
    """Main migration function"""
    project_root = Path(__file__).parent.parent  # Go up to project root
    migrator = ImportMigrator(str(project_root))
    
    results = migrator.migrate_project()
    
    if results['errors']:
        print("\n⚠️ Migration completed with errors. Please review the error files manually.")
        return 1
    else:
        print("\n🎉 Migration completed successfully!")
        return 0


if __name__ == "__main__":
    exit(main())