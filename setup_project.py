import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Union

class ProjectGenerator:
    def __init__(self, base_dir: str = "story-generation-pipeline"):
        self.base_dir = Path(base_dir)
        self.file_contents = self._get_file_contents()

    def generate_project(self):
        """Generate the entire project structure with files and content."""
        print(f"Generating project in {self.base_dir}")
        
        # Create base directory if it doesn't exist
        self.base_dir.mkdir(exist_ok=True)
        
        # Generate project structure
        self._create_directory_structure()
        self._create_files()
        self._create_package_json()
        self._create_env_files()
        
        print("Project generation complete!")

    def _create_directory_structure(self):
        """Create all directories in the project."""
        directories = [
            "src/config",
            "src/core/pipeline",
            "src/core/models",
            "src/core/data-fabric",
            "src/generators",
            "src/formatters",
            "src/utils",
            "src/types",
            "tests/unit",
            "tests/integration",
            "tests/fixtures/book-concepts",
            "tests/fixtures/chapter-outlines",
            "tests/fixtures/responses",
            "examples",
            "scripts",
            "docs/api",
            "docs/models",
            "docs/pipeline",
            "docs/examples"
        ]

        for directory in directories:
            (self.base_dir / directory).mkdir(parents=True, exist_ok=True)
            (self.base_dir / directory / ".gitkeep").touch()

    def _create_files(self):
        """Create all files with their default content."""
        for file_path, content in self.file_contents.items():
            full_path = self.base_dir / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            if isinstance(content, dict):
                with open(full_path, 'w', encoding='utf-8') as f:
                    json.dump(content, f, indent=2)
            else:
                with open(full_path, 'w', encoding='utf-8') as f:
                    f.write(content)

    def _create_package_json(self):
        """Create package.json with default configuration."""
        package_json = {
            "name": "story-generation-pipeline",
            "version": "1.0.0",
            "description": "AI-powered story generation pipeline using multiple LLM models",
            "main": "src/index.js",
            "scripts": {
                "start": "node src/index.js",
                "test": "jest",
                "lint": "eslint src/",
                "format": "prettier --write \"src/**/*.js\"",
                "docs": "jsdoc -c jsdoc.json"
            },
            "dependencies": {
                "axios": "^1.6.0",
                "dotenv": "^16.3.1",
                "winston": "^3.11.0"
            },
            "devDependencies": {
                "jest": "^29.7.0",
                "eslint": "^8.53.0",
                "prettier": "^3.1.0",
                "jsdoc": "^4.0.2"
            }
        }
        
        with open(self.base_dir / 'package.json', 'w', encoding='utf-8') as f:
            json.dump(package_json, f, indent=2)

    def _create_env_files(self):
        """Create .env and .env.example files."""
        env_content = """# API Keys
OPENAI_API_KEY=your-openai-key
OPENAI_ORG_ID=your-org-id
LOCAL_MODELS_API_KEY=your-local-key

# Endpoints
VLLM_ENDPOINT=http://localhost:8000
DATA_FABRIC_ENDPOINT=https://datafabric.example.com

# Data Fabric Settings
DATA_FABRIC_CLIENT_ID=your-client-id
DATA_FABRIC_CLIENT_SECRET=your-client-secret

# Environment
NODE_ENV=development
DEBUG=true

# Logging
LOG_LEVEL=debug
LOG_FILE_PATH=./logs/story-generation.log
"""
        
        with open(self.base_dir / '.env.example', 'w', encoding='utf-8') as f:
            f.write(env_content)
        
        shutil.copy(self.base_dir / '.env.example', self.base_dir / '.env')

    def _get_file_contents(self) -> Dict[str, str]:
        """Define default content for key files."""
        return {
            # Config files
            "src/config/base.config.js": self._get_base_config_content(),
            "src/config/models.config.js": self._get_models_config_content(),
            
            # Core files
            "src/core/pipeline/controller.js": self._get_pipeline_controller_content(),
            "src/core/models/openai.js": self._get_openai_integration_content(),
            "src/core/models/llama.js": self._get_llama_integration_content(),
            
            # Generator files
            "src/generators/payloads.js": self._get_payload_generator_content(),
            
            # Formatter files
            "src/formatters/amazon.js": self._get_amazon_formatter_content(),
            
            # Utility files
            "src/utils/logger.js": self._get_logger_content(),
            
            # Documentation files
            "README.md": self._get_readme_content(),
            
            # Example files
            "examples/basic-usage.js": self._get_basic_example_content(),
            
            # Git files
            ".gitignore": self._get_gitignore_content()
        }

    def _get_base_config_content(self) -> str:
        return '''// Base configuration for the story generation pipeline
export const baseConfig = {
  features: {
    useDataFabric: false,
    useOpenAI: true,
    useLocalModels: false,
    useAssistants: true,
    enableModelFallback: true
  },
  // ... other configuration
};'''

    def _get_models_config_content(self) -> str:
        return '''// Model-specific configurations
export const modelConfigs = {
  openai: {
    default: 'gpt-4-turbo-preview',
    fallback: 'gpt-3.5-turbo',
    // ... model configurations
  },
  llama2: {
    model: 'TheBloke/Llama-2-70B-Chat-AWQ',
    // ... model configurations
  }
};'''

    def _get_pipeline_controller_content(self) -> str:
        return '''// Pipeline controller implementation
import { config } from '../../config';
import { PayloadGenerator } from '../../generators/payloads';

export class PipelineController {
  constructor() {
    this.config = config;
    this.payloadGenerator = new PayloadGenerator();
  }
  
  // ... controller implementation
}'''

    def _get_openai_integration_content(self) -> str:
        return '''// OpenAI integration
export class OpenAIClient {
  constructor(apiKey) {
    this.apiKey = apiKey;
  }
  
  // ... OpenAI implementation
}'''

    def _get_llama_integration_content(self) -> str:
        return '''// Llama integration
export class LlamaClient {
  constructor(endpoint) {
    this.endpoint = endpoint;
  }
  
  // ... Llama implementation
}'''

    def _get_payload_generator_content(self) -> str:
        return '''// Payload generator for different models
export class PayloadGenerator {
  constructor(config) {
    this.config = config;
  }
  
  // ... payload generator implementation
}'''

    def _get_amazon_formatter_content(self) -> str:
        return '''// Amazon Books formatter
export class AmazonFormatter {
  constructor() {
    this.kindleFormatting = {
      pageBreaks: "<!-- pagebreak -->",
      chapterStart: "<!-- chapter start -->",
      // ... other formatting
    };
  }
  
  // ... formatter implementation
}'''

    def _get_logger_content(self) -> str:
        return '''// Logging utility
import winston from 'winston';

export const logger = winston.createLogger({
  level: process.env.LOG_LEVEL || 'info',
  format: winston.format.json(),
  // ... logger configuration
});'''

    def _get_readme_content(self) -> str:
        return '''# Story Generation Pipeline

An AI-powered story generation system using multiple LLM models.

## Features
- Multi-model support (OpenAI, Llama 2)
- Data Fabric integration
- Amazon Books formatting
- Comprehensive testing suite

## Installation
```bash
npm install
cp .env.example .env
# Configure your environment variables
```

## Usage
```javascript
import { PipelineController } from './src/core/pipeline';

const pipeline = new PipelineController();
const book = await pipeline.generateBook(bookConcept);
```

## Documentation
See the /docs directory for detailed documentation.
'''

    def _get_basic_example_content(self) -> str:
        return '''// Basic usage example
import { PipelineController } from '../src/core/pipeline';
import { config } from '../src/config';

async function generateBook() {
  const pipeline = new PipelineController(config);
  
  const bookConcept = {
    title: "The AI Chronicles",
    genre: "Science Fiction",
    summary: "A tale of artificial intelligence and human creativity"
  };
  
  const book = await pipeline.generateBook(bookConcept);
  console.log("Book generated successfully:", book);
}

generateBook().catch(console.error);
'''

    def _get_gitignore_content(self) -> str:
        return '''# Dependencies
node_modules/

# Environment
.env
.env.local

# Logs
logs/
*.log

# Build
dist/
build/

# IDE
.idea/
.vscode/

# Testing
coverage/

# Misc
.DS_Store
*.pem
'''

if __name__ == "__main__":
    generator = ProjectGenerator()
    generator.generate_project()