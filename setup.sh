#!/bin/bash
set -e

# Set proper locale for handling UTF-8 characters
export LC_ALL=C
export LANG=C

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 your_project_name"
    echo "Example: $0 my_awesome_project"
    exit 1
fi

PROJECT_NAME=$1
if ! [[ "$PROJECT_NAME" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
    echo "❌ '$PROJECT_NAME' is not a valid Python package name (letters, digits and _ only)."
    exit 1
fi
if [ -d "src/crewai_template" ] && [ -e "src/$PROJECT_NAME" ]; then
    echo "❌ src/$PROJECT_NAME already exists. Choose another name."
    exit 1
fi

# Escape a value for the replacement half of sed's s/…/…/.
sed_escape() { printf '%s' "$1" | sed 's/[&/\]/\\&/g'; }
# The same, for a value that goes inside a double-quoted TOML string.
toml_escape() { sed_escape "$(printf '%s' "$1" | sed 's/[\"]/\\&/g')"; }

PROJECT_NAME_PASCAL=$(echo "$PROJECT_NAME" | perl -pe 's/(^|_)./uc($&)/ge;s/_//g')

echo "🚀 Setting up your project: $PROJECT_NAME"

echo "📁 Renaming directories..."
if [ -d "src/crewai_template" ]; then
    mv src/crewai_template "src/$PROJECT_NAME"
fi

echo "📝 Updating file contents..."
find . -type f -not -path '*/\.*' -not -path '*/venv/*' -not -name 'setup.sh' -exec sed -i.bak "s/crewai_template/$PROJECT_NAME/g" {} +
find . -type f -not -path '*/\.*' -not -path '*/venv/*' -not -name 'setup.sh' -exec sed -i.bak "s/CrewaiTemplate/$PROJECT_NAME_PASCAL/g" {} +

echo "📝 Updating README.md..."
if [ -f "README.md" ]; then
    sed -i.bak "s/^# crewAI Template/# $PROJECT_NAME_PASCAL/" README.md
fi

# Clean up backup files
find . -name "*.bak" -type f -delete

echo "✨ Initial setup complete!"
echo

echo "📝 Let's update your project details:"
echo

read -r -p "Enter project description (press Enter to skip): " PROJECT_DESCRIPTION
if [ ! -z "$PROJECT_DESCRIPTION" ]; then
    sed -i.bak "s/description = \".*\"/description = \"$(toml_escape "$PROJECT_DESCRIPTION")\"/" pyproject.toml
    rm pyproject.toml.bak
fi

echo "Enter author details:"
read -r -p "Name (press Enter to skip): " AUTHOR_NAME
read -r -p "Email (press Enter to skip): " AUTHOR_EMAIL

NAME_TOML=$(toml_escape "$AUTHOR_NAME")
EMAIL_TOML=$(toml_escape "$AUTHOR_EMAIL")
if [ ! -z "$AUTHOR_NAME" ] || [ ! -z "$AUTHOR_EMAIL" ]; then
    if [ -z "$AUTHOR_EMAIL" ]; then
        sed -i.bak "s/authors = \[.*\]/authors = [{ name = \"$NAME_TOML\" }]/" pyproject.toml
    elif [ -z "$AUTHOR_NAME" ]; then
        sed -i.bak "s/authors = \[.*\]/authors = [{ email = \"$EMAIL_TOML\" }]/" pyproject.toml
    else
        sed -i.bak "s/authors = \[.*\]/authors = [{ name = \"$NAME_TOML\", email = \"$EMAIL_TOML\" }]/" pyproject.toml
    fi
    rm pyproject.toml.bak
fi

echo
echo "📚 Would you like to update the README.md now? (y/N)"
read -r response
if [[ "$response" =~ ^([yY][eE][sS]|[yY])+$ ]]; then
    if command -v nano >/dev/null 2>&1; then
        nano README.md
    elif command -v vim >/dev/null 2>&1; then
        vim README.md
    else
        echo "Please manually edit README.md with your preferred editor"
    fi
fi

echo
echo "🎉 Setup complete! Your project is ready to go!"
echo
echo "Next steps:"
echo "1. Review pyproject.toml if you need to make additional changes"
echo "2. Copy .env.example to .env and add your API keys"
echo "3. Start developing your AI crew!"

echo
echo "📄 Would you like to set up your environment file now? (y/N)"
read -r response
if [[ "$response" =~ ^([yY][eE][sS]|[yY])+$ ]]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "✅ Created .env file"

        echo "Would you like to add your OpenAI API key now? (y/N)"
        read -r api_response
        if [[ "$api_response" =~ ^([yY][eE][sS]|[yY])+$ ]]; then
            read -r -p "Enter your OpenAI API key: " API_KEY
            if [ ! -z "$API_KEY" ]; then
                sed -i.bak "s/OPENAI_API_KEY=.*/OPENAI_API_KEY=$(sed_escape "$API_KEY")/" .env
                rm .env.bak
                echo "✅ API key added to .env"
            fi
        else
            echo "⚠️ Remember to add your API key to .env before running the project"
        fi
    else
        echo "❌ .env.example not found!"
    fi
fi

echo
echo "🐳 Would you like to start the Docker container now? (y/N)"
read -r response
if [[ "$response" =~ ^([yY][eE][sS]|[yY])+$ ]]; then
    if ! command -v docker >/dev/null 2>&1; then
        echo "❌ Docker is not installed. Please install Docker first."
    else
        if [ -f "docker-compose.yml" ]; then
            echo "🚀 Starting Docker containers..."
            docker compose up --build
        else
            echo "❌ docker-compose.yml not found!"
        fi
    fi
fi
