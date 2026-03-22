import tkinter as tk
from tkinter import messagebox
import random, math, copy

# --- CONSTANTS ---
ROWS, COLS = 6, 7
PLAYER, AI, EMPTY = 1, 2, 0

# --- COLORS & STYLES ---
BACKGROUND_COLOR = "#1e1f29"
PLAYER_COLOR = "#ff595e"
AI_COLOR = "#1982c4"
BUTTON_HOVER = "#9d4edd"
GRID_COLOR = "#ffffff"
QUOTE_COLOR = "#adb5bd"


# ----------------------------
#   GAME LOGIC FUNCTIONS
# ----------------------------

def create_board():
    # Create a 6x7 matrix initialized with 0 (EMPTY)
    return [[0]*COLS for _ in range(ROWS)]

def is_valid_location(b, c):
    # A column is valid if the topmost row is still empty
    return b[0][c] == 0

def get_next_open_row(b, c):
    # Find the lowest empty cell in the given column
    for r in range(ROWS-1, -1, -1):
        if b[r][c] == 0:
            return r

def drop_piece(b, r, c, p):
    # Place the player's or AI's piece in the board
    b[r][c] = p

def winning_move(board, piece):
    # Check horizontally, vertically and diagonally for a connect-4 win condition
    for c in range(COLS-3):
        for r in range(ROWS):
            if all(board[r][c+i] == piece for i in range(4)): return True
    for c in range(COLS):
        for r in range(ROWS-3):
            if all(board[r+i][c] == piece for i in range(4)): return True
    for c in range(COLS-3):
        for r in range(ROWS-3):
            if all(board[r+i][c+i] == piece for i in range(4)): return True
    for c in range(COLS-3):
        for r in range(3, ROWS):
            if all(board[r-i][c+i] == piece for i in range(4)): return True
    return False


# -------------------------------------------------------
#   EVALUATION FUNCTION  (HEURISTIC for Game Tree leaves)
# -------------------------------------------------------
def evaluate_window(window, piece):
    """
    Evaluate a single group of 4 cells (window) and assign a score
    based on how favorable it is for the current piece.
    """
    score = 0
    opp_piece = PLAYER if piece == AI else AI

    # Reward good patterns for AI
    if window.count(piece) == 4:
        score += 100         # Best case - winning position
    elif window.count(piece) == 3 and window.count(EMPTY) == 1:
        score += 10          # Almost winning
    elif window.count(piece) == 2 and window.count(EMPTY) == 2:
        score += 5           # Decent setup

    # Penalize if opponent is about to win
    if window.count(opp_piece) == 3 and window.count(EMPTY) == 1:
        score -= 80
    return score


def score_position(board, piece):
    """
    Compute the overall board score from the AI’s perspective.
    This acts as a heuristic evaluation at the leaf nodes of the Game Tree.
    """
    score = 0

    # Encourage playing in the center column (strategically stronger)
    center = [board[r][COLS//2] for r in range(ROWS)]
    score += center.count(piece) * 6

    # Check all horizontal windows of 4
    for r in range(ROWS):
        row = [board[r][c] for c in range(COLS)]
        for c in range(COLS-3):
            score += evaluate_window(row[c:c+4], piece)

    # Check all vertical windows of 4
    for c in range(COLS):
        col = [board[r][c] for r in range(ROWS)]
        for r in range(ROWS-3):
            score += evaluate_window(col[r:r+4], piece)

    # Check both diagonals
    for r in range(ROWS-3):
        for c in range(COLS-3):
            score += evaluate_window([board[r+i][c+i] for i in range(4)], piece)
            score += evaluate_window([board[r+3-i][c+i] for i in range(4)], piece)

    return score


def get_valid_locations(b):
    # Return list of columns that can accept a piece
    return [c for c in range(COLS) if is_valid_location(b, c)]


# -------------------------------------------------------
#   MINIMAX FUNCTION (The Game Tree Core)
# -------------------------------------------------------
def minimax(board, depth, alpha, beta, maximizing):
    """
    The MINIMAX algorithm with Alpha-Beta pruning:
    - Recursively builds and explores the Game Tree.
    - Evaluates all possible moves up to a certain depth.
    - Chooses the optimal move assuming perfect play from both sides.
    """

    valid = get_valid_locations(board)
    # Terminal state occurs when:
    # 1. Either player wins OR 2. The board is full
    terminal = winning_move(board, PLAYER) or winning_move(board, AI) or not valid

    # Base case of recursion (leaf node)
    if depth == 0 or terminal:
        # If AI has won → big positive score
        if winning_move(board, AI):
            return (None, 1e6)
        # If Player has won → big negative score
        elif winning_move(board, PLAYER):
            return (None, -1e6)
        # Otherwise, return heuristic score of this board
        else:
            return (None, score_position(board, AI))

    # -------------------------------------------
    # MAXIMIZING PLAYER (AI's turn)
    # -------------------------------------------
    if maximizing:
        value = -math.inf
        column = random.choice(valid)  # default random choice

        # For every possible move, simulate dropping AI’s piece
        for c in valid:
            row = get_next_open_row(board, c)
            temp_board = copy.deepcopy(board)
            drop_piece(temp_board, row, c, AI)

            # Recursive call — switch to minimizing (player) turn
            new_score = minimax(temp_board, depth-1, alpha, beta, False)[1]

            # Choose the move that maximizes the AI's score
            if new_score > value:
                value = new_score
                column = c

            # Alpha-beta pruning logic:
            # Alpha = best value achievable by MAX so far
            alpha = max(alpha, value)
            if alpha >= beta:
                # No need to check further (cut branch)
                break

        return column, value

    # -------------------------------------------
    # MINIMIZING PLAYER (Human Player’s turn)
    # -------------------------------------------
    else:
        value = math.inf
        column = random.choice(valid)

        for c in valid:
            row = get_next_open_row(board, c)
            temp_board = copy.deepcopy(board)
            drop_piece(temp_board, row, c, PLAYER)

            # Recursive call — now it's AI's turn
            new_score = minimax(temp_board, depth-1, alpha, beta, True)[1]

            # Choose the move that minimizes the player's score
            if new_score < value:
                value = new_score
                column = c

            # Update beta and prune if possible
            beta = min(beta, value)
            if alpha >= beta:
                break

        return column, value


# ----------------------------
#   MAIN GAME CLASS
# ----------------------------
class ConnectFour:
    def __init__(self, root):
        self.root = root
        self.root.title("Connect Four — Game Tree Edition")
        self.root.state("zoomed")
        self.root.configure(bg=BACKGROUND_COLOR)
        self.create_mode_screen()

    def clear_screen(self):
        for w in self.root.winfo_children():
            w.destroy()

    def create_mode_screen(self):
        # Menu screen to select difficulty (depth of Game Tree search)
        self.clear_screen()
        title = tk.Label(self.root, text="CONNECT FOUR", font=("Arial Black", 50, "bold"),
                         bg=BACKGROUND_COLOR, fg="white")
        title.pack(pady=60)
        quote = tk.Label(self.root, text="“Every move counts. Think ahead, play smart!”",
                         font=("Comic Sans MS", 18, "italic"), fg=QUOTE_COLOR, bg=BACKGROUND_COLOR)
        quote.pack(pady=10)

        frame = tk.Frame(self.root, bg=BACKGROUND_COLOR)
        frame.pack(expand=True)

        def styled_btn(text, color, command):
            b = tk.Button(frame, text=text, font=("Arial Rounded MT Bold", 22),
                          bg=color, fg="white", activebackground="#9d4edd",
                          width=12, padx=20, pady=10, relief="flat", command=command)
            b.pack(pady=25)
            return b

        # Difficulty corresponds to Game Tree search depth
        styled_btn("EASY", "#38b000", lambda: self.start_game(2))
        styled_btn("MEDIUM", "#ffb703", lambda: self.start_game(4))
        styled_btn("HARD", "#d62828", lambda: self.start_game(6))

        quote2 = tk.Label(self.root,
                          text="Developed with ❤️ using Game Trees (Minimax + Alpha-Beta Pruning)",
                          font=("Verdana", 12), fg="#a0a0a0", bg=BACKGROUND_COLOR)
        quote2.pack(side="bottom", pady=20)

    def start_game(self, depth):
        # Start a new game and set AI search depth (difficulty)
        self.difficulty = depth
        self.board = create_board()
        self.turn = PLAYER
        self.clear_screen()
        self.create_game_ui()

    def create_game_ui(self):
        header = tk.Frame(self.root, bg=BACKGROUND_COLOR)
        header.pack(pady=10)

        tk.Label(header, text="Connect Four — Game Tree Edition",
                 font=("Arial Black", 24), fg="white", bg=BACKGROUND_COLOR).pack(side="left", padx=30)

        back_btn = tk.Button(header, text="⟵ BACK", font=("Arial", 14, "bold"),
                             bg="#44475a", fg="white", relief="flat", padx=15, pady=8,
                             command=self.create_mode_screen)
        back_btn.pack(side="right", padx=30)

        quote = tk.Label(self.root, text="“Outsmart the AI... if you can 😎”",
                         font=("Comic Sans MS", 18, "italic"), bg=BACKGROUND_COLOR, fg=QUOTE_COLOR)
        quote.pack(pady=5)

        # Game board visualization
        self.canvas = tk.Canvas(self.root, width=COLS * 100, height=ROWS * 100,
                                bg=BACKGROUND_COLOR, highlightthickness=0)
        self.canvas.pack(expand=True)
        self.draw_board()
        self.root.bind("<Button-1>", self.mouse_click)

    def draw_board(self):
        self.canvas.delete("all")
        for c in range(COLS):
            for r in range(ROWS):
                x, y = c * 100, r * 100
                self.canvas.create_oval(x+10, y+10, x+90, y+90,
                                        fill="white", outline=GRID_COLOR, width=3)
                if self.board[r][c] == PLAYER:
                    self.canvas.create_oval(x+10, y+10, x+90, y+90, fill=PLAYER_COLOR)
                elif self.board[r][c] == AI:
                    self.canvas.create_oval(x+10, y+10, x+90, y+90, fill=AI_COLOR)

    def mouse_click(self, event):
        # Player move
        col = event.x // 100
        if is_valid_location(self.board, col):
            row = get_next_open_row(self.board, col)
            drop_piece(self.board, row, col, PLAYER)
            if winning_move(self.board, PLAYER):
                self.draw_board()
                messagebox.showinfo("Result", "🎉 You Win!")
                self.create_mode_screen()
                return
            self.turn = AI
            self.draw_board()
            # Trigger AI move after a short delay
            self.root.after(600, self.ai_move)

    def ai_move(self):
        # AI selects best move using Game Tree (Minimax)
        col, _ = minimax(self.board, self.difficulty, -math.inf, math.inf, True)
        if col is not None and is_valid_location(self.board, col):
            row = get_next_open_row(self.board, col)
            drop_piece(self.board, row, col, AI)
            if winning_move(self.board, AI):
                self.draw_board()
                messagebox.showinfo("Result", "🤖 AI Wins!")
                self.create_mode_screen()
                return
        self.draw_board()
        self.turn = PLAYER


# ----------------------------
#   MAIN LOOP
# ----------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = ConnectFour(root)
    root.mainloop()