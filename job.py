import ollama
import os
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt
from rich.syntax import Syntax
from rich.table import Table
from rich import print as rprint
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()

class EnhancedAgent:
    
    def __init__(self):
        self.agent = ollama.Client()
        self.model = 'qwen2.5-coder:7b'
        self.conversation_history = []
        
    def ask(self, prompt, show_thinking=False):
        """Ask the agent a question"""
        try:
            if show_thinking:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    console=console
                ) as progress:
                    progress.add_task(description="Thinking...", total=None)
                    response = self.agent.generate(model=self.model, prompt=prompt)
            else:
                response = self.agent.generate(model=self.model, prompt=prompt)
            
            return response['response']
        except Exception as e:
            return f"Error: {str(e)}"
    
    def read_file(self, filename, line=None):
        """Read a file or specific lines around a given line number"""
        try:
            if not os.path.exists(filename):
                return None, f"File '{filename}' not found!"

            with open(filename, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            # اگر line مشخص نشده → کل فایل
            if line is None:
                return ''.join(lines), None

            # line ها برای کاربر 1-based هستن
            total_lines = len(lines)
            target = line - 1  

            if target < 0 or target >= total_lines:
                return None, f"Line {line} is out of range (file has {total_lines} lines)"

            start = max(0, target - 2)
            end = min(total_lines, target + 3)

            selected_lines = lines[start:end]

            return ''.join(selected_lines), None

        except Exception as e:
            return None, f"Error reading file: {str(e)}"
        
    def write_file(self, filename, content):
        """Write content to a file"""
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(content)
            return True, f"Successfully wrote to '{filename}'"
        except Exception as e:
            return False, f"Error writing file: {str(e)}"
    
    def debug_file(self, filename, line=None):
        """Debug a code file"""
        if not line:
            content, error = self.read_file(filename)
            if error:
                return error
            
            console.print(Panel(f"[yellow]Debugging file: {filename}[/yellow]", expand=False))
            
            prompt = f"""Please analyze this code and provide:
1. Any bugs or errors you find
2. Suggestions for improvements
3. Best practices that should be applied

Code:
```
{content}
```

Provide a clear, structured response."""
        else:
            content, error = self.read_file(filename, line)
            if error:
                return error
                
            console.print(Panel(f"[yellow]Debugging file: {filename} : line {line}[/yellow]", expand=False))
            
            prompt = f"""Please analyze this line of code and provide:
1. Any bugs or errors you find
2. Suggestions for improvements
3. Best practices that should be applied
notice this is the part of codes dont sensitive to variable declaration for example if in this lines i use
X variable dont say it is not declare because it is a part of code chekc the logic and bugs in code
Code:
```
{content}
```

Provide a clear, structured response."""
        
        response = self.ask(prompt, show_thinking=True)
        return response
    
    def refactor_file(self, filename, instructions=""):
        """Refactor/rewrite a file based on instructions"""
        content, error = self.read_file(filename)
        if error:
            return error
        
        console.print(Panel(f"[yellow]Refactoring file: {filename}[/yellow]", expand=False))
        
        prompt = f"""Please refactor this code with the following instructions:
{instructions if instructions else 'Improve code quality, readability, and follow best practices'}

Original code:
```
{content}
```

Provide ONLY the refactored code without explanations. Make sure it's complete and functional."""
        
        response = self.ask(prompt, show_thinking=True)
        
        # Extract code from response (remove markdown if present)
        code = response.strip()
        if '```' in code:
            # Extract code between backticks
            parts = code.split('```')
            for part in parts:
                if part.strip() and not part.strip().startswith(('python', 'javascript', 'java', 'cpp', 'c')):
                    code = part.strip()
                    break
        
        # Ask for confirmation
        console.print("\n[bold cyan]Refactored Code:[/bold cyan]")
        syntax = Syntax(code, "python", theme="monokai", line_numbers=True)
        console.print(syntax)
        
        confirm = Prompt.ask("\n[yellow]Save this refactored code?[/yellow]", choices=["y", "n"], default="n")
        
        if confirm.lower() == 'y':
            # Backup original
            backup_name = f"{filename}.backup"
            self.write_file(backup_name, content)
            console.print(f"[green]✓[/green] Backed up original to '{backup_name}'")
            
            # Write new code
            success, msg = self.write_file(filename, code)
            return msg
        else:
            return "Refactoring cancelled."
    
    def show_help(self):
        """Display help information"""
        table = Table(title="Available Commands", show_header=True, header_style="bold magenta")
        table.add_column("Command", style="cyan", width=30)
        table.add_column("Description", style="green")
        
        table.add_row("/help", "Show this help message")
        table.add_row("/read <filename>", "Read and display a file")
        table.add_row("/debug <filename>", "Debug and analyze a code file")
        table.add_row("/debug_line <filename> <line>", "Debug and analyze a specific line")
        table.add_row("/refactor <filename>", "Refactor a code file with AI suggestions")
        table.add_row("/write <filename>", "Create or overwrite a file with AI help")
        table.add_row("/clear", "Clear the screen")
        table.add_row("/q or /quit", "Exit the program")
        
        console.print(table)

def main():
    agent = EnhancedAgent()
    
    # Welcome banner
    console.print(Panel.fit(
        "[bold cyan]🤖 Enhanced AI Agent[/bold cyan]\n"
        "[dim]Powered by Ollama + Qwen 2.5[/dim]\n\n"
        "Type [yellow]/help[/yellow] for available commands",
        border_style="cyan"
    ))
    
    # Initial greeting
    greeting = agent.ask("Say a brief, friendly greeting to a developer who just started the AI assistant.", show_thinking=True)
    console.print(f"\n[bold green]Agent:[/bold green] {greeting}\n")
    
    while True:
        # Get user input with rich prompt
        user_input = Prompt.ask("\n[bold blue]You[/bold blue]")
        
        if not user_input.strip():
            continue
        
        # Handle commands
        if user_input.startswith('/'):
            parts = user_input.split(maxsplit=1)
            command = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ""
            
            if command in ['/q', '/quit']:
                console.print("[yellow]Goodbye! 👋[/yellow]")
                break
            
            elif command == '/help':
                agent.show_help()
            
            elif command == '/clear':
                os.system('clear' if os.name != 'nt' else 'cls')
            
            elif command == '/read':
                if not args:
                    console.print("[red]Error: Please specify a filename[/red]")
                    continue
                
                content, error = agent.read_file(args)
                if error:
                    console.print(f"[red]{error}[/red]")
                else:
                    # Try to detect language for syntax highlighting
                    ext = os.path.splitext(args)[1]
                    lang_map = {'.py': 'python', '.js': 'javascript', '.java': 'java', 
                               '.cpp': 'cpp', '.c': 'c', '.html': 'html', '.css': 'css'}
                    lang = lang_map.get(ext, 'python')
                    
                    syntax = Syntax(content, lang, theme="monokai", line_numbers=True)
                    console.print(Panel(syntax, title=f"[cyan]{args}[/cyan]", border_style="cyan"))
            
            elif command == '/debug':
                if not args:
                    console.print("[red]Error: Please specify a filename[/red]")
                    continue
                
                result = agent.debug_file(args)
                console.print(Panel(Markdown(result), title="[cyan]Debug Analysis[/cyan]", border_style="green"))
            
            elif command == '/debug_line':
                if not args:
                    console.print("[red]Error: Please specify a filename and line number[/red]")
                    continue
                
                # Split args into filename and line number
                arg_parts = args.split(maxsplit=1)
                if len(arg_parts) != 2:
                    console.print("[red]Error: Please provide both filename and line number[/red]")
                    console.print("[yellow]Usage: /debug_line <filename> <line_number>[/yellow]")
                    continue
                
                filename = arg_parts[0]
                try:
                    line_number = int(arg_parts[1])
                except ValueError:
                    console.print(f"[red]Error: '{arg_parts[1]}' is not a valid line number[/red]")
                    continue
                
                result = agent.debug_file(filename, line_number)
                console.print(Panel(Markdown(result), title=f"[cyan]Debug Analysis - Line {line_number}[/cyan]", border_style="green"))

            elif command == '/refactor':
                if not args:
                    console.print("[red]Error: Please specify a filename[/red]")
                    continue
                
                # Ask for additional instructions
                instructions = Prompt.ask("[yellow]Any specific refactoring instructions?[/yellow] (press Enter to skip)", default="")
                result = agent.refactor_file(args, instructions)
                console.print(f"\n[green]{result}[/green]")
            
            elif command == '/write':
                if not args:
                    console.print("[red]Error: Please specify a filename[/red]")
                    continue
                
                instructions = Prompt.ask("[yellow]What should the file contain?[/yellow]")
                
                console.print(Panel(f"[yellow]Creating file: {args}[/yellow]", expand=False))
                
                prompt = f"""Create a file with the following requirements:
{instructions}

Provide ONLY the code/content without explanations."""
                
                content = agent.ask(prompt, show_thinking=True)
                
                # Clean up markdown
                if '```' in content:
                    parts = content.split('```')
                    for part in parts:
                        if part.strip() and not part.strip().startswith(('python', 'javascript', 'java')):
                            content = part.strip()
                            break
                
                success, msg = agent.write_file(args, content)
                console.print(f"[{'green' if success else 'red'}]{msg}[/{'green' if success else 'red'}]")
            
            else:
                console.print(f"[red]Unknown command: {command}[/red]")
                console.print("[yellow]Type /help for available commands[/yellow]")
        
        else:
            # Regular conversation
            response = agent.ask(user_input, show_thinking=True)
            console.print(f"\n[bold green]Agent:[/bold green] {response}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted. Goodbye! 👋[/yellow]")
    except Exception as e:
        console.print(f"\n[red]Fatal error: {str(e)}[/red]")