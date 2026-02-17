import os, time, yaml, sys
import datetime
from colorama import Fore, Style

from .utility_print import print_error, print_line, print_line_space, print_progress, print_space, print_star, print_success, print_strategies
from .strategy_defaults import add_default_components

def read_yaml_file(file_path):
    """Reads a YAML file and returns the loaded data."""
    with open(file_path, 'r') as f:
        return yaml.safe_load(f)

def file_exists(file_path):
    """Checks if a file exists at the given path."""
    return os.path.exists(file_path)

def read_strategies_file(base_dir, filename='0_Strategies.yml'):
    """Reads the strategies YAML file from the base directory."""
    strategies_file = os.path.join(base_dir, filename)
    if not file_exists(strategies_file):
        raise FileNotFoundError(f"File not found: {strategies_file}")
    return read_yaml_file(strategies_file)

def read_add_strategies_file(base_dir, filename='0_Strategies_add.yml'):
    """Reads the add strategies YAML file from the base directory."""
    add_file_path = os.path.join(base_dir, filename)
    if not file_exists(add_file_path):
        return None
    return read_yaml_file(add_file_path)

def read_session_file(base_dir, filename='set_session.yml'):
    """
    Reads the session YAML file from the 0Login subdirectory.
    If base_dir is CodeLib, uses its parent directory.
    """
    # Adjust base directory if we're in CodeLib folder
    if os.path.basename(base_dir) == 'CodeLib':
        base_dir = os.path.dirname(base_dir)
    
    session_file = os.path.join(base_dir, '0Login', filename)
    if not file_exists(session_file):
        raise FileNotFoundError(f"File not found: {session_file}")
    return read_yaml_file(session_file)

def set_api_session(api):
    """
    Sets the API session using credentials from the session YAML file.
    Looks for set_session.yml in the calling program's directory.
    Must be called first in the main program to authenticate the API client.
    """
    start_time = time.time()
    try:
        # Get the calling program's directory
        caller_dir = None
        try:
            caller_script = sys.argv[0] if len(sys.argv) > 0 else ''
            caller_dir = os.path.dirname(os.path.abspath(caller_script)) if caller_script else None
        except Exception:
            caller_dir = None
        
        if caller_dir is None:
            raise FileNotFoundError("Could not determine calling program's directory")
        
        cred_file = os.path.join(caller_dir, '0Login', 'set_session.yml')
        if not os.path.exists(cred_file):
            raise FileNotFoundError(f"File not found: {cred_file}")
        
        session_data = read_yaml_file(cred_file)
        api.set_session(
            userid=session_data['userid'],
            password=session_data['password'],
            usertoken=session_data['usertoken']
        )
    except Exception as e:
        print_error(f"Failed to set API session: {e}")
    finally:
        end_time = time.time()
        print_progress(f"Time taken for set_api_session", end_time - start_time)
        print_line_space()
        

def load_strategies(api):
    """
    Loads trading strategies from 0_Strategies.yml, filters out inactive ones, and adds default components.
    Looks for 0_Strategies.yml in the calling program's directory.
    Must be called after setting the API session in the main program.
    Returns a list of active strategies with default components added.
    """
    
    # Get the calling program's directory
    caller_dir = None
    try:
        caller_script = sys.argv[0] if len(sys.argv) > 0 else ''
        caller_dir = os.path.dirname(os.path.abspath(caller_script)) if caller_script else None
    except Exception:
        caller_dir = None
    
    if caller_dir is None:
        raise FileNotFoundError("Could not determine calling program's directory")
    
    parent_dir = caller_dir
    
    try:
        strategies = read_strategies_file(parent_dir)
        if not isinstance(strategies, list):
            raise ValueError("YAML file must contain a list of strategies.")
        
        print(Fore.LIGHTYELLOW_EX + f"Loaded {len(strategies)} strategies from 0_Strategies.yml:" + Style.RESET_ALL)
        
        
        if not strategies:
            return []
        
        # Filter active strategies and check for duplicates
        filtered_strategies = []
        seen_strategy_numbers = set()
        
        for strategy in strategies:
            strategy_number = strategy.get('strategy_number')
            strategy['api'] = api 
            # Check for duplicate strategy numbers
            if strategy_number in seen_strategy_numbers:
                print(Fore.RED + f"Duplicate strategy_number found: {strategy_number}. Program will exit." + Style.RESET_ALL)
                exit(1)
            seen_strategy_numbers.add(strategy_number)
            
            # Skip strategies where the algorithm is turned off
            if not strategy.get('algo_active', True):
                print(Fore.RED + f"algo_active is False for strategy_number {strategy_number}. Not adding to strategies." + Style.RESET_ALL)
                continue
            
            # Add default components and include in filtered list
            add_default_components(strategy)
            filtered_strategies.append(strategy)
        
        print_strategies(filtered_strategies)
        print_success(f"Loaded {len(filtered_strategies)} strategies successfully!")
        return filtered_strategies
        
    except Exception as e:
        print(Fore.RED + f"Error loading strategies: {e}" + Style.RESET_ALL)
        return []

def try_add_strategies(api,strategies):
    """
    Processes strategy modifications based on 0_Strategies_add.yml instructions.
    Supports adding (A), replicating (R), closing (C), or deleting (D) strategies.
    Looks for 0_Strategies_add.yml in the calling program's directory.
    Must be called after loading strategies to update the strategies list.
    The 0_Strategies_add.yml file will be deleted after successful processing.
    """
    
    # Get the calling program's directory
    caller_dir = None
    try:
        caller_script = sys.argv[0] if len(sys.argv) > 0 else ''
        caller_dir = os.path.dirname(os.path.abspath(caller_script)) if caller_script else None
    except Exception:
        caller_dir = None
    
    if caller_dir is None:
        raise FileNotFoundError("Could not determine calling program's directory")
    
    parent_dir = caller_dir
    add_file_path = os.path.join(parent_dir, '0_Strategies_add.yml')
    try:
        add_strategies = read_add_strategies_file(parent_dir)
        if not add_strategies or not isinstance(add_strategies, list):
            return
        
        # Check for duplicates within add file
        add_numbers = set()
        for strategy in add_strategies:
            strategy_number = strategy.get('strategy_number')
            strategy['api'] = api  # Attach API object to each strategy in add_strategies
            if strategy_number in add_numbers:
                print(Fore.RED + f"Duplicate strategy_number found within 0_Strategies_add.yml: {strategy_number}. Please fix the file. Skipping add." + Style.RESET_ALL)
                return
            add_numbers.add(strategy_number)
        
        # Process modifications
        main_numbers = set(s.get('strategy_number') for s in strategies)
        to_add = []
        to_delete = set()
        now_time = datetime.datetime.now().strftime('%H:%M:%S')
        
        for strategy in add_strategies:
            try:
                strategy_number = strategy.get('strategy_number')
                mode = strategy.get('mode', '').strip().upper() if strategy.get('mode') else ''
                strategy_active = strategy.get('strategy_active', True)
                
                if mode == 'C':  # Close strategy
                    _close_strategy(strategies, strategy_number, now_time)
                elif mode == 'D':  # Delete strategy
                    to_delete.add(strategy_number)
                elif mode == 'R':  # Replicate strategy
                    _replicate_strategy(strategies, strategy_number, main_numbers, to_add)
                else:  # Add new strategy
                    _add_new_strategy(strategy, strategy_number, strategy_active, main_numbers, to_add)
                    
            except Exception as e:
                print(Fore.RED + f"Error processing record in 0_Strategies_add.yml: {e}" + Style.RESET_ALL)
        
        # Apply deletions and additions
        _apply_deletions(strategies, to_delete)
        _apply_additions(strategies, to_add)

        # Delete the 0_Strategies_add.yml file after successful processing
        if os.path.exists(add_file_path):
            try:
                os.remove(add_file_path)
                print(Fore.GREEN + "Successfully deleted 0_Strategies_add.yml after processing" + Style.RESET_ALL)
            except Exception as e:
                print(Fore.RED + f"Error deleting 0_Strategies_add.yml: {e}" + Style.RESET_ALL)
        
    except Exception as e:
        print(Fore.RED + f"Unexpected error in try_add_strategies: {e}" + Style.RESET_ALL)

def _close_strategy(strategies, strategy_number, now_time):
    """Helper function to close a strategy by setting trade_end_time."""
    for strategy in strategies:
        if strategy.get('strategy_number') == strategy_number:
            strategy['trade_end_time'] = now_time
            print(Fore.YELLOW + f"trade_end_time updated to {now_time} for strategy_number {strategy_number} (mode C)" + Style.RESET_ALL)
            return
    print(Fore.RED + f"strategy_number {strategy_number} not found for mode C (close)." + Style.RESET_ALL)

def _replicate_strategy(strategies, strategy_number, main_numbers, to_add):
    """Helper function to replicate a strategy with 'E' suffix."""
    from CodeLib.strategy_defaults import add_default_components
    
    for strategy in strategies:
        if strategy.get('strategy_number') == strategy_number:
            new_strategy_number = str(strategy_number) + 'E'
            if new_strategy_number not in main_numbers and all(r.get('strategy_number') != new_strategy_number for r in to_add):
                new_strategy = strategy.copy()
                new_strategy['strategy_number'] = new_strategy_number
                add_default_components(new_strategy)
                to_add.append(new_strategy)
                print(Fore.GREEN + f"Replicated strategy_number {strategy_number} as {new_strategy_number} (mode R)" + Style.RESET_ALL)
            else:
                print(Fore.RED + f"Replicated strategy_number {new_strategy_number} already exists. Skipping." + Style.RESET_ALL)
            return
    print(Fore.RED + f"strategy_number {strategy_number} not found for mode R (replicate)." + Style.RESET_ALL)

def _add_new_strategy(strategy, strategy_number, strategy_active, main_numbers, to_add):
    """Helper function to add a new strategy."""
    from CodeLib.strategy_defaults import add_default_components
    
    if not strategy_active:
        print(Fore.YELLOW + f"strategy_active is False for strategy_number {strategy_number}. Not adding to strategies table." + Style.RESET_ALL)
        return
    
    if strategy_number not in main_numbers and all(r.get('strategy_number') != strategy_number for r in to_add):
        add_default_components(strategy)
        to_add.append(strategy)
    else:
        print(Fore.RED + f"Duplicate strategy_number found in main strategies: {strategy_number}. Skipping this record from add." + Style.RESET_ALL)

def _apply_deletions(strategies, to_delete):
    """Helper function to delete strategies from the main list."""
    if not to_delete:
        return
    
    try:
        existing_numbers = set(s.get('strategy_number') for s in strategies)
        actually_deleted = existing_numbers & to_delete
        strategies[:] = [s for s in strategies if s.get('strategy_number') not in to_delete]
        
        for strategy_number in actually_deleted:
            print(Fore.YELLOW + f"Deleted strategy_number {strategy_number} from strategies (mode D)" + Style.RESET_ALL)
        for strategy_number in to_delete - actually_deleted:
            print(Fore.RED + f"strategy_number {strategy_number} not found for mode D (delete)." + Style.RESET_ALL)
    except Exception as e:
        print(Fore.RED + f"Error deleting strategies: {e}" + Style.RESET_ALL)

def _apply_additions(strategies, to_add):
    """Helper function to add new strategies to the main list."""
    if not to_add:
        return
    
    try:
       
        strategies.extend(to_add)
        print(Fore.GREEN + f"Added {len(to_add)} new/replicated strategies from 0_Strategies_add.yml." + Style.RESET_ALL)
        print_strategies(to_add)
    except Exception as e:
        print(Fore.RED + f"Error adding new/replicated strategies: {e}" + Style.RESET_ALL)
