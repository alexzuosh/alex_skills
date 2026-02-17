import argparse
import requests
import sys
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table
from rich import box

def install_dependencies():
    """Install required packages if not present."""
    try:
        import requests
        import rich
    except ImportError:
        import subprocess
        print("Installing dependencies...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "requests", "rich"])

def get_rising_repos(language=None, days=30):
    """Fetch repos created in the last N days, sorted by stars."""
    date_since = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    query = f"created:>{date_since}"
    if language:
        query += f" language:{language}"
    
    url = "https://api.github.com/search/repositories"
    params = {
        "q": query,
        "sort": "stars",
        "order": "desc",
        "per_page": 20
    }
    
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        return response.json().get("items", [])
    except requests.exceptions.RequestException as e:
        console = Console()
        console.print(f"[bold red]Error fetching data from GitHub:[/bold red] {e}")
        return []

def get_popular_repos(language=None):
    """Fetch most starred repos of all time."""
    query = "stars:>1000"
    if language:
        query += f" language:{language}"
    
    url = "https://api.github.com/search/repositories"
    params = {
        "q": query,
        "sort": "stars",
        "order": "desc",
        "per_page": 20
    }

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        return response.json().get("items", [])
    except requests.exceptions.RequestException as e:
        console = Console()
        console.print(f"[bold red]Error fetching data from GitHub:[/bold red] {e}")
        return []

def display_repos(repos, title):
    console = Console()
    table = Table(title=title, box=box.ROUNDED, show_lines=True, expand=True)

    table.add_column("Rank", style="cyan", justify="center", width=4)
    table.add_column("Repository / URL", style="magenta", ratio=7)
    table.add_column("Description", style="white", ratio=3)

    for i, repo in enumerate(repos, 1):
        name = repo['full_name']
        url = repo['html_url']
        desc = repo['description'] or "No description provided."
        stars = f"{repo['stargazers_count']:,}"
        lang = repo['language'] or "N/A"
        
        # Combine name, URL, stars, and lang into one cell since we removed the specific columns
        # This keeps the info available but emphasizes the Repo/URL as requested
        repo_info = f"[bold text_link={url}]{name}[/bold text_link]\n[blue]{url}[/blue]\n[yellow]⭐ {stars}[/yellow] • [green]{lang}[/green]"
        
        table.add_row(str(i), repo_info, desc)

    console.print(table)

def main():
    install_dependencies()
    
    parser = argparse.ArgumentParser(description="Find popular and rising GitHub repositories.")
    parser.add_argument("category", choices=["popular", "rising"], help="Category of repositories to find")
    parser.add_argument("--language", "-l", help="Filter by programming language (e.g., python, rust)")
    parser.add_argument("--days", "-d", type=int, default=30, help="Days to look back for rising repos (default: 30)")

    args = parser.parse_args()

    if args.category == "rising":
        title = f"🚀 Rising GitHub Repositories (Created in last {args.days} days)"
        if args.language:
            title += f" for {args.language}"
        repos = get_rising_repos(args.language, args.days)
        if not repos:
             print("No rising repositories found matching criteria.")
             return
        display_repos(repos, title)
    else:
        title = "⭐ Most Popular GitHub Repositories (All Time)"
        if args.language:
             title += f" for {args.language}"
        repos = get_popular_repos(args.language)
        if not repos:
             print("No popular repositories found matching criteria.")
             return
        display_repos(repos, title)

if __name__ == "__main__":
    main()
