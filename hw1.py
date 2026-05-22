import time
import numpy as np
from gridgame import *

import random
import numpy as np
import argparse

parser = argparse.ArgumentParser()
parser.add_argument(
    '--weighting',
    choices=['uniform', 'shape', 'shape_color'],
    default='shape_color',
    help="Weighting strategy: uniform = no weights, shape = bias by shape size, shape_color = bias by shape size and color reuse (default)"
)
parser.add_argument('--seed', type=int, default=40)
parser.add_argument('--gs', type=int, default=6)
parser.add_argument('--delay', type=int, default=0.01)
args = parser.parse_args()

SEED = args.seed
random.seed(SEED)
np.random.seed(SEED)
##############################################################################################################################

# You can visualize what your code is doing by setting the GUI argument in the following line to true.
# The render_delay_sec argument allows you to slow down the animation, to be able to see each step more clearly.

# For your final submission, please set the GUI option to False.

# The gs argument controls the grid size. You should experiment with various sizes to ensure your code generalizes.
# Please do not modify or remove lines 18 and 19.

##############################################################################################################################

game = ShapePlacementGrid(GUI=True, render_delay_sec=args.delay, gs=args.gs, num_colored_boxes=5)
shapePos, currentShapeIndex, currentColorIndex, grid, placedShapes, done = game.execute('export')
np.savetxt('initial_grid.txt', grid, fmt="%d")

##############################################################################################################################

# Initialization

# shapePos is the current position of the brush.

# currentShapeIndex is the index of the current brush type being placed (order specified in gridgame.py, and assignment instructions).

# currentColorIndex is the index of the current color being placed (order specified in gridgame.py, and assignment instructions).

# grid represents the current state of the board. 
    
    # -1 indicates an empty cell
    # 0 indicates a cell colored in the first color (indigo by default)
    # 1 indicates a cell colored in the second color (taupe by default)
    # 2 indicates a cell colored in the third color (veridian by default)
    # 3 indicates a cell colored in the fourth color (peach by default)

# placedShapes is a list of shapes that have currently been placed on the board.
    
    # Each shape is represented as a list containing three elements: a) the brush type (number between 0-8), 
    # b) the location of the shape (coordinates of top-left cell of the shape) and c) color of the shape (number between 0-3)

    # For instance [0, (0,0), 2] represents a shape spanning a single cell in the color 2=veridian, placed at the top left cell in the grid.

# done is a Boolean that represents whether coloring constraints are satisfied. Updated by the gridgames.py file.

##############################################################################################################################

shapePos, currentShapeIndex, currentColorIndex, grid, placedShapes, done = game.execute('export')

print(shapePos, currentShapeIndex, currentColorIndex, grid, placedShapes, done)

####################################################
# Timing your code's execution for the leaderboard.
####################################################

start = time.time()  # <- do not modify this.

##########################################
# Write all your code in the area below. 
##########################################

while not done:
    shapePos, currentShapeIndex, currentColorIndex, grid, placedShapes, done = game.execute('export')
    if done:
        break

    gs = game.gridSize

    # Enumerate all legal (shape, position, color) placements.
    legal = []
    for s_idx, shape in enumerate(game.shapes):
        sh_rows, sh_cols = shape.shape
        for y in range(gs - sh_rows + 1):
            for x in range(gs - sh_cols + 1):
                # Fit check: all filled shape cells must land on empty grid cells.
                fits = True
                for i in range(sh_rows):
                    for j in range(sh_cols):
                        if shape[i, j] and grid[y + i, x + j] != -1:
                            fits = False
                            break
                    if not fits:
                        break
                if not fits:
                    continue

                # Adjacency check: try each color.
                for color in range(4):
                    ok = True
                    for i in range(sh_rows):
                        for j in range(sh_cols):
                            if not shape[i, j]:
                                continue
                            r, c = y + i, x + j
                            for (nr, nc) in [(r-1,c),(r+1,c),(r,c-1),(r,c+1)]:
                                if 0 <= nr < gs and 0 <= nc < gs:
                                    if grid[nr, nc] == color:
                                        ok = False
                                        break
                            if not ok:
                                break
                        if not ok:
                            break
                    if ok:
                        legal.append((s_idx, (x, y), color))

    if not legal:
        print("Stuck, no legal placement available")
        break

    # First-choice local search: pick a random neighbor per the chosen weighting.
    if args.weighting == 'uniform':
        s_idx, (tx, ty), color = random.choice(legal)
    elif args.weighting == 'shape':
        weights = [int(game.shapes[s].sum()) for (s, _, _) in legal]
        s_idx, (tx, ty), color = random.choices(legal, weights=weights, k=1)[0]
    else:  # 'shape_color'
        used_colors = set(grid[grid != -1].flatten().tolist())
        weights = []
        for (s, _, c) in legal:
            shape_cells = int(game.shapes[s].sum())
            color_bonus = 4 if c in used_colors else 1
            weights.append(shape_cells * color_bonus)
        s_idx, (tx, ty), color = random.choices(legal, weights=weights, k=1)[0]
    
    # Switch to the chosen shape.
    while currentShapeIndex != s_idx:
        game.execute('switchshape')
        _, currentShapeIndex, _, _, _, _ = game.execute('export')

    # Switch to the chosen color.
    while currentColorIndex != color:
        game.execute('switchcolor')
        _, _, currentColorIndex, _, _, _ = game.execute('export')

    # Walk the brush to (tx, ty).
    shapePos, _, _, _, _, _ = game.execute('export')
    cx, cy = shapePos[0], shapePos[1]
    while cx < tx:
        game.execute('right')
        shapePos, _, _, _, _, _ = game.execute('export')
        if shapePos[0] == cx: break
        cx = shapePos[0]
    while cx > tx:
        game.execute('left')
        shapePos, _, _, _, _, _ = game.execute('export')
        if shapePos[0] == cx: break
        cx = shapePos[0]
    while cy < ty:
        game.execute('down')
        shapePos, _, _, _, _, _ = game.execute('export')
        if shapePos[1] == cy: break
        cy = shapePos[1]
    while cy > ty:
        game.execute('up')
        shapePos, _, _, _, _, _ = game.execute('export')
        if shapePos[1] == cy: break
        cy = shapePos[1]

    game.execute('place')


########################################

# Do not modify any of the code below. 

########################################

end=time.time()

def score(placedShapes, alpha=1.0, beta=0.5):
    """
    Score a valid coloring. Higher is better.
    score = -alpha * (#shapes placed) - beta * (#distinct colors used)
    """
    num_shapes = len(placedShapes)
    distinct_colors = len({color for (_, _, color) in placedShapes})
    return -alpha * num_shapes - beta * distinct_colors, num_shapes, distinct_colors


# Usage after the search finishes:
shapePos, currentShapeIndex, currentColorIndex, grid, placedShapes, done = game.execute('export')
s, n_shapes, n_colors = score(placedShapes)
print(f"Shapes placed: {n_shapes}")
print(f"Distinct colors: {n_colors}")
print(f"Score: {s:.2f}")


np.savetxt('grid.txt', grid, fmt="%d")
with open("shapes.txt", "w") as outfile:
    outfile.write(str(placedShapes))
with open("time.txt", "w") as outfile:
    outfile.write(str(end-start))
