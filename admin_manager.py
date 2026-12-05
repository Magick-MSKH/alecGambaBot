import sheets_sync
import sqlite3
import database
import admin_manager

ADMIN_IDS = ["UCHpI9dGQrVLLCMv-raEoJ7w", "UCa1X6pPmo2pFomK9T308BKg", "UCbs1mvFRAd_D7ATvWIFPG0g", "UCr9EAyXltNes4Km4iqYmLcg", "UCFjzgN21rXjulNVDMalGx8A", "UCB5LIBt42kbPzWUBXwyjh1Q"]
# @magicmskh, @barelyalec, @notalecprobably, @bunnyisdreaming6081, @gracefulgwaelin, @danielleb1126

IS_BETTING_OPEN = False
IS_BETTING_LOCKED = False
VALID_OPTIONS = []
CURRENT_QUESTION = ""
ACTIVE_GAMBA_CAP = None

def process_admin_command(sender_id, sender_name, message_text):
    global IS_BETTING_OPEN, IS_BETTING_LOCKED, VALID_OPTIONS, CURRENT_QUESTION

    if not message_text or not message_text.startswith("!"):
        return None

    parts = message_text.strip().split()
    if not parts:
        return None

    command = parts[0].lower()
    s_name_clean = str(sender_name).strip().lower() if sender_name else ""
    
    is_admin_name = (
        "magickmskh" in s_name_clean or
        "bunnyisdreaming" in s_name_clean or
        "consoleadmin" in s_name_clean or
        "barelyalec" in s_name_clean or
        "notalecprobably" in s_name_clean or
        "gracefulgwaelin" in s_name_clean or
        "danielleb1126" in s_name_clean
    )

    is_authorized = sender_id in ADMIN_IDS or is_admin_name
    
    if not is_authorized:
        return None

    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 1: !gamba_open [option1,option2] [Question text...] [Cap amount]
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    if command == "!gamba_open":
        global ACTIVE_GAMBA_CAP, VALID_OPTIONS, IS_BETTING_OPEN, IS_BETTING_LOCKED, IS_BOT_RUNNING, CURRENT_QUESTION

        raw_words = [word.strip() for word in message_text.split() if word.strip()]
        if len(raw_words) < 3:
            return "⚠️ Usage: !gamba_open [option1,option2] [Question text...] (Betting Cap)"
        
        options_raw = raw_words[1]
        final_word = raw_words[-1]
        active_cap = None

        if final_word.isdigit():
            active_cap = int(final_word)
            description_words = raw_words[2:-1]
        else:
            description_words = raw_words[2:]
        
        description_raw = " ".join(description_words)
        CURRENT_QUESTION = description_raw

        VALID_OPTIONS = [opt.strip().lower() for opt in options_raw.split(",")]
        IS_BETTING_OPEN = True
        IS_BETTING_LOCKED = False
        ACTIVE_GAMBA_CAP = active_cap

        database.mirror_gamba_session_state("OPEN", description_raw, VALID_OPTIONS, active_cap)

        if ACTIVE_GAMBA_CAP == None:
            return f"🎰 BETTING OPENED! 🎰 | ❓:{description_raw} | 📋Choices: {VALID_OPTIONS} | 👉Type !gamba [amount|all|half] [choice] to play!"
        else:
            return f"🎰 BETTING OPENED! 🎰 | ❓:{description_raw} | 📋Choices: {VALID_OPTIONS} | 👉Bets are capped at {active_cap:,} points!"

    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 2: !gamba_lock
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    elif command == "!gamba_lock":
        if not IS_BETTING_OPEN:
            return "⚠️ There is no active betting pool open to lock."
        if IS_BETTING_LOCKED:
            return "⚠️ Betting is already locked!"

        IS_BETTING_LOCKED = True

        database.mirror_gamba_session_state("LOCKED", admin_manager.CURRENT_QUESTION, admin_manager.VALID_OPTIONS, admin_manager.ACTIVE_GAMBA_CAP)

        return "🔒 TIME IS UP! Betting is now officially LOCKED. No more entries will be accepted! 🔒"

    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 2b: !gamba_unlock
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    elif command == "!gamba_unlock":
        if not IS_BETTING_OPEN:
            return "⚠️ There is no active betting pool open to unlock."
        if not IS_BETTING_LOCKED:
            return "⚠️ Betting is already unlocked!"

        IS_BETTING_LOCKED = False

        database.mirror_gamba_session_state("OPEN", admin_manager.CURRENT_QUESTION, admin_manager.VALID_OPTIONS, admin_manager.ACTIVE_GAMBA_CAP)

        return "🔓 Betting has been UNLOCKED! 🔓"

    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 3: !gamba_win [winning_option]
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    elif command == "!gamba_win":
        if not IS_BETTING_OPEN:
            return "⚠️ There is no active betting pool to resolve right now."
        
        if len(parts) < 2:
            return f"⚠️ Usage: !gamba_win [option] (Valid options are: {', '.join(VALID_OPTIONS)})"
            
        winning_choice = parts[1].lower()
        if winning_choice not in VALID_OPTIONS:
            return f"❌ Invalid option. Choose from: {', '.join(VALID_OPTIONS)}"

        winners_paid = database.resolve_bets(winning_choice)
        
        IS_BETTING_OPEN = False
        IS_BETTING_LOCKED = False
        VALID_OPTIONS = []
        CURRENT_QUESTION = ""

        database.clear_persistent_gamba()
        
        return f"🏆 BET RESOLVED! The winning choice was '{winning_choice}'. Paid out 2x to {winners_paid} winners! 💰"

    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 4: !gamba_cancel
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    elif command == "!gamba_cancel":
        if not IS_BETTING_OPEN:
            return "⚠️ There is no active betting pool to cancel."

        count, refund_msg = database.cancel_and_refund_bets()
        
        IS_BETTING_OPEN = False
        IS_BETTING_LOCKED = False
        VALID_OPTIONS = []
        CURRENT_QUESTION = ""
        
        return f"🔄 BET CANCELLED: All points have been safely returned to players."

    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 5: !give [username] [amount]
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    elif command == "!give":
        if len(parts) < 3:
            return "⚠️ Usage: !give [username] [amount]"
            
        target_username = parts[1]
        if database.get_balance(target_username) == None:
            return f"❌ {target_username} does not exist!"
        try:
            amount = int(parts[2])
            database.add_points(target_username, amount)
            new_balance = database.get_balance(target_username)
            return f"🎁 Awarded {amount} points to {target_username}! New balance: {new_balance}"
        except ValueError:
            return "❌ Error: Amount must be a whole number."

    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 5b: !give_all [amount]
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    elif command == "!give_all":
        if len(parts) < 2:
            return "⚠️ Usage: !give_all [amount]"

        amount_str = parts[1]
        try:
            amount = int(amount_str)
            database.add_points_to_all_registered(amount)
            sheets_sync.sync_to_google_sheets()
            return f"🎉 Giving {amount} points to ALL users! 🎁"

        except ValueError:
            return "❌ Error: Amount must be an integer."
        except Exception as e:
            return f"❌ Database error: {str(e)}"

    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 5c: !give_active [amount]
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    elif command == "!give_active":
        if len(parts) < 2:
            return "⚠️ Usage: !give_active [amount]"

            amount_str = parts[1]
            try:
                amount = int(amount_str)
                points_manager.DistributeActivePoints(amount)
                sheets_sync.sync_to_google_sheets()
                return f"💸🎉 Giving {amount} points to Active users! 🎁"

            except ValueError:
                return "❌ Error: Amount must be an integer."
            except Exception as e:
                return f"❌ Database error: {str(e)}"

    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 6: !reset_user [username]
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=

    elif command == "!reset_user":
        if len(parts) < 2:
            return "⚠️ Usage: !reset_user [username]"
            
        target_username = parts[1]
        try:
            database.add_points(target_username, 0) 
            conn = sqlite3.connect(database.DB_NAME)
            cursor = conn.cursor()
            cursor.execute("UPDATE users SET points = 1000 WHERE username = ?", (target_username,))
            conn.commit()
            conn.close()
            return f"🔄 Reset points for @{target_username} back to 1000."
        except Exception as e:
            return f"❌ Reset error: {str(e)}"
    
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 7: !quit
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=

    elif command == "!quit":
        if sender_name in ["ConsoleAdmin", "magickmskh", "barelyalec", "bunnyisdreaming"]:
            import main
            main.IS_BOT_RUNNING = False
            return "🤖 SHUTTING DOWN: Closing local tasks and closing Chrome window context 🛑"

    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=
    # COMMAND 8: !gamba_goal [points_needed] [Goal Description]
    # -=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=-=

    elif command == "!gamba_goal":
        if len(parts) < 3:
            return "⚠️ Usage: !gamba_goal [points_needed] [Goal Description]"

        try:
            points_needed = int(parts[1])
            goal_text = " ".join(parts[2:])

            database.set_new_global_goal(goal_text, points_needed)
            return f"🎯 NEW GOAL SET! '{goal_text}' | 📊 Points Needed: {points_needed:,}"
        except ValueError:
            return "❌ Error: Points needed must be an INTEGER!"
        except Exception as e:
            return f"🐞 [DEBUG] Error setting goal: {e}"

    return None

def get_current_pool_info():
    if not IS_BETTING_OPEN:
        return "🎲 No active betting pool is open right now."

    return (f"🎰 ACTIVE POOL {'🔒LOCKED!' if IS_BETTING_LOCKED else '🟢OPEN!'} ❓:{CURRENT_QUESTION} | 📋 CHOICES: {', '.join(VALID_OPTIONS)} | {f'👉 Bets capped at {ACTIVE_GAMBA_CAP}' if ACTIVE_GAMBA_CAP is not None else '👉Type !gamba [amount] [choice] to play!'}")

def check_and_execute_boot_recovery():
    global IS_BETTING_OPEN, IS_BETTING_LOCKED, VALID_OPTIONS
    
    recovered = database.recover_gamba_session_from_crash()
    
    if recovered:
        print("🚨 [CRASH RECOVERY ENGINE ACTIVATED] Restoring live gambling session parameters...")
        
        VALID_OPTIONS = recovered["options"]
        if recovered["status"] == "OPEN":
            IS_BETTING_OPEN = True
            IS_BETTING_LOCKED = False
        elif recovered["status"] == "LOCKED":
            IS_BETTING_OPEN = True
            IS_BETTING_LOCKED = True

        for username, option, amount in recovered["bets"]:
            database.place_bet(username, amount, option)
            
        print(f"✅ Re-synchronized State: [{recovered['status']}] with {len(recovered['bets'])} bets restored!")
