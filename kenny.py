from flask import Flask, render_template, request, redirect, url_for, session, flash
import os

# Initialization
app = Flask(__name__)
# Kinahanglan ni para sa sessions/login
app.secret_key = os.urandom(24)

# --- Game Data (Initial Scores, Names, ug Players) ---
# Bag-ong structure para maka-apil sa Player data
game_data = {
    'team_a': 0,
    'team_b': 0,
    'team_a_name': 'HOME TEAM',
    'team_b_name': 'AWAY TEAM',
    'players_a': [
        {'id': 1, 'name': 'Player Dajay', 'score': 0},
        {'id': 2, 'name': 'Player Bustamante', 'score': 0}
    ],
    'players_b': [
        {'id': 1, 'name': 'Player Tanggol', 'score': 0},
        {'id': 2, 'name': 'Player Miguelito', 'score': 0}
    ]
}


# --- Login Logic Functions ---
def is_logged_in():
    return 'logged_in' in session and session['logged_in']


def required_login(func):
    """Decorator to protect admin-only routes"""

    def wrapper(*args, **kwargs):
        if not is_logged_in():
            flash('Kinahanglan ka mo-login isip Admin para maka-access.', 'error')
            return redirect(url_for('login'))
        return func(*args, **kwargs)

    wrapper.__name__ = func.__name__  # Necessary for Flask
    return wrapper


# --- Routes ---

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        # Simple Hardcoded Check (for demo only)
        if username == 'admin' and password == 'password':
            session['logged_in'] = True
            flash('Malampuson ka nga naka-login!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Sayop nga Username o Password.', 'error')

    # Simple login form (kinahanglan ang bag-ong login.html)
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    flash('You are logout.', 'info')
    return redirect(url_for('index'))


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        action = request.form.get('action')
        team = request.form.get('team')  # 'a' or 'b'
        player_id = request.form.get('player_id')  # ID sa player

        if action == 'reset':
            # ACTION: RESET SCORE (Admin only)
            if is_logged_in():
                game_data['team_a'] = 0
                game_data['team_b'] = 0
                for p in game_data['players_a']: p['score'] = 0
                for p in game_data['players_b']: p['score'] = 0
                flash('Gi-reset ang tanang scores.', 'success')
            else:
                flash('Only admin can do this.', 'error')


        elif action == 'update_names' and is_logged_in():
            # ACTION: UPDATE TEAM NAMES (Admin only)
            new_name_a = request.form.get('team_a_name_input')
            new_name_b = request.form.get('team_b_name_input')

            if new_name_a and new_name_a.strip():
                game_data['team_a_name'] = new_name_a.strip().upper()
            if new_name_b and new_name_b.strip():
                game_data['team_b_name'] = new_name_b.strip().upper()
            flash('Gi-update ang mga team names.', 'success')


        elif action in ['add_one', 'minus_one']:
            # ACTION: TEAM SCORE UPDATE (+1 or -1)
            points = 1 if action == 'add_one' else -1
            if team == 'a':
                game_data['team_a'] += points
            elif team == 'b':
                game_data['team_b'] += points


        elif action == 'player_add_point' and player_id:
            # ACTION: PLAYER SCORE UPDATE (+1)
            player_id = int(player_id)

            # Pangitaon ang player ug i-add ang point
            found = False
            for player_list in [game_data['players_a'], game_data['players_b']]:
                for player in player_list:
                    if player['id'] == player_id:
                        player['score'] += 1

                        # I-update pud ang total team score
                        if player in game_data['players_a']:
                            game_data['team_a'] += 1
                        elif player in game_data['players_b']:
                            game_data['team_b'] += 1

                        found = True
                        break
                if found: break

        # I-sort ang players para sa MVP tracking
        game_data['players_a'].sort(key=lambda p: p['score'], reverse=True)
        game_data['players_b'].sort(key=lambda p: p['score'], reverse=True)

        # Redirect human sa POST
        return redirect(url_for('index'))

    # MVP Calculation (Simple: highest score sa tanan)
    all_players = game_data['players_a'] + game_data['players_b']
    if all_players:
        # Paggamit og max() aron makita ang player nga dunay pinakadakong score
        mvp_candidate = max(all_players, key=lambda p: p['score'])
        mvp_name = mvp_candidate['name'] if mvp_candidate['score'] > 0 else 'TBD'
    else:
        mvp_name = 'No Players'

    return render_template('index.html', game_data=game_data, logged_in=is_logged_in(), mvp_name=mvp_name)


@app.route('/admin_players', methods=['GET', 'POST'])
@required_login  # Protected route: admin ra ang maka-access
def admin_players():
    if request.method == 'POST':
        action = request.form.get('action')
        team = request.form.get('team')  # 'a' or 'b'

        if action == 'add_player' and team:
            new_player_name = request.form.get('player_name_input')
            if new_player_name and new_player_name.strip():
                new_player_name = new_player_name.strip()

                # I-generate ang unique ID
                current_players = game_data['players_a'] + game_data['players_b']
                new_id = 1
                if current_players:
                    new_id = max(p['id'] for p in current_players) + 1

                new_player = {'id': new_id, 'name': new_player_name, 'score': 0}

                if team == 'a':
                    game_data['players_a'].append(new_player)
                    flash(f'Gi-add ang player: {new_player_name} sa {game_data["team_a_name"]}.', 'success')
                elif team == 'b':
                    game_data['players_b'].append(new_player)
                    flash(f'Gi-add ang player: {new_player_name} sa {game_data["team_b_name"]}.', 'success')

        return redirect(url_for('admin_players'))

    return render_template('admin_players.html', game_data=game_data)


if __name__ == '__main__':
    app.run(debug=True)