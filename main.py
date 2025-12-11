import pygame
import sys
import math
from pathlib import Path
import xml.etree.ElementTree as ET

# Initialize Pygame
pygame.init()

# Constants
WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 800
CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600
TOOLBAR_WIDTH = 200
COLOR_PALETTE_HEIGHT = 100

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
DARK_GRAY = (100, 100, 100)
LIGHT_GRAY = (230, 230, 230)
BLUE = (0, 120, 215)

class Tool:
    BRUSH = "brush"
    LINE = "line"
    RECTANGLE = "rectangle"
    CIRCLE = "circle"
    ERASER = "eraser"
    FILL = "fill"

class DrawingApp:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("Professional Asset Creator")
        self.clock = pygame.time.Clock()
        
        # Canvas setup
        self.canvas = pygame.Surface((CANVAS_WIDTH, CANVAS_HEIGHT))
        self.canvas.fill(WHITE)
        self.canvas_rect = pygame.Rect(20, 20, CANVAS_WIDTH, CANVAS_HEIGHT)
        
        # Drawing state
        self.current_tool = Tool.BRUSH
        self.current_color = BLACK
        self.brush_size = 3
        self.drawing = False
        self.last_pos = None
        self.start_pos = None
        
        # Stroke paths for SVG export
        self.strokes = []
        self.current_stroke = None
        
        # Undo/Redo system
        self.history = [self.canvas.copy()]
        self.history_index = 0
        self.stroke_history = [[]]
        
        # UI elements
        self.setup_ui()
        
        # Color palette
        self.color_palette = [
            BLACK, WHITE, (255, 0, 0), (0, 255, 0), (0, 0, 255),
            (255, 255, 0), (255, 0, 255), (0, 255, 255),
            (128, 0, 0), (0, 128, 0), (0, 0, 128), (128, 128, 128)
        ]
        
    def setup_ui(self):
        toolbar_x = CANVAS_WIDTH + 40
        
        # Tool buttons
        self.tool_buttons = {
            Tool.BRUSH: pygame.Rect(toolbar_x, 20, 180, 40),
            Tool.LINE: pygame.Rect(toolbar_x, 70, 180, 40),
            Tool.RECTANGLE: pygame.Rect(toolbar_x, 120, 180, 40),
            Tool.CIRCLE: pygame.Rect(toolbar_x, 170, 180, 40),
            Tool.ERASER: pygame.Rect(toolbar_x, 220, 180, 40),
            Tool.FILL: pygame.Rect(toolbar_x, 270, 180, 40),
        }
        
        # Control buttons
        self.clear_button = pygame.Rect(toolbar_x, 350, 85, 35)
        self.undo_button = pygame.Rect(toolbar_x + 95, 350, 85, 35)
        self.export_button = pygame.Rect(toolbar_x, 400, 180, 40)
        
        # Brush size slider
        self.brush_slider_rect = pygame.Rect(toolbar_x, 480, 180, 20)
        self.brush_slider_handle = pygame.Rect(toolbar_x + (self.brush_size - 1) * 18, 475, 15, 30)
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
                
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    mouse_pos = event.pos
                    
                    # Check toolbar buttons
                    for tool, rect in self.tool_buttons.items():
                        if rect.collidepoint(mouse_pos):
                            self.current_tool = tool
                            return True
                    
                    # Check control buttons
                    if self.clear_button.collidepoint(mouse_pos):
                        self.clear_canvas()
                    elif self.undo_button.collidepoint(mouse_pos):
                        self.undo()
                    elif self.export_button.collidepoint(mouse_pos):
                        self.export_svg()
                    
                    # Check color palette
                    elif self.check_color_palette(mouse_pos):
                        pass
                    
                    # Check brush size slider
                    elif self.brush_slider_rect.collidepoint(mouse_pos):
                        self.dragging_slider = True
                        self.update_brush_size(mouse_pos)
                    
                    # Start drawing on canvas
                    elif self.canvas_rect.collidepoint(mouse_pos):
                        self.drawing = True
                        canvas_pos = (mouse_pos[0] - self.canvas_rect.x, 
                                    mouse_pos[1] - self.canvas_rect.y)
                        self.start_pos = canvas_pos
                        self.last_pos = canvas_pos
                        
                        if self.current_tool == Tool.BRUSH or self.current_tool == Tool.ERASER:
                            self.current_stroke = {
                                'tool': self.current_tool,
                                'color': self.current_color if self.current_tool == Tool.BRUSH else WHITE,
                                'size': self.brush_size,
                                'points': [canvas_pos]
                            }
                        elif self.current_tool == Tool.FILL:
                            self.flood_fill(canvas_pos)
                            
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    if self.drawing:
                        if self.current_tool in [Tool.LINE, Tool.RECTANGLE, Tool.CIRCLE]:
                            mouse_pos = event.pos
                            if self.canvas_rect.collidepoint(mouse_pos):
                                end_pos = (mouse_pos[0] - self.canvas_rect.x, 
                                         mouse_pos[1] - self.canvas_rect.y)
                                self.draw_shape(self.start_pos, end_pos)
                        
                        if self.current_stroke:
                            self.strokes.append(self.current_stroke)
                            self.current_stroke = None
                        
                        self.save_state()
                        self.drawing = False
                    
                    self.dragging_slider = False
                    
            elif event.type == pygame.MOUSEMOTION:
                if hasattr(self, 'dragging_slider') and self.dragging_slider:
                    self.update_brush_size(event.pos)
                    
                if self.drawing and self.canvas_rect.collidepoint(event.pos):
                    canvas_pos = (event.pos[0] - self.canvas_rect.x, 
                                event.pos[1] - self.canvas_rect.y)
                    
                    if self.current_tool == Tool.BRUSH:
                        self.draw_brush(self.last_pos, canvas_pos)
                        self.current_stroke['points'].append(canvas_pos)
                    elif self.current_tool == Tool.ERASER:
                        self.draw_eraser(self.last_pos, canvas_pos)
                        self.current_stroke['points'].append(canvas_pos)
                    
                    self.last_pos = canvas_pos
                    
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_z and pygame.key.get_mods() & pygame.KMOD_CTRL:
                    self.undo()
                elif event.key == pygame.K_s and pygame.key.get_mods() & pygame.KMOD_CTRL:
                    self.export_svg()
                    
        return True
    
    def draw_brush(self, start, end):
        pygame.draw.line(self.canvas, self.current_color, start, end, self.brush_size)
        pygame.draw.circle(self.canvas, self.current_color, end, self.brush_size // 2)
    
    def draw_eraser(self, start, end):
        pygame.draw.line(self.canvas, WHITE, start, end, self.brush_size * 2)
        pygame.draw.circle(self.canvas, WHITE, end, self.brush_size)
    
    def draw_shape(self, start, end):
        if self.current_tool == Tool.LINE:
            pygame.draw.line(self.canvas, self.current_color, start, end, self.brush_size)
            self.strokes.append({
                'tool': Tool.LINE,
                'color': self.current_color,
                'size': self.brush_size,
                'points': [start, end]
            })
            
        elif self.current_tool == Tool.RECTANGLE:
            rect = pygame.Rect(min(start[0], end[0]), min(start[1], end[1]),
                             abs(end[0] - start[0]), abs(end[1] - start[1]))
            pygame.draw.rect(self.canvas, self.current_color, rect, self.brush_size)
            self.strokes.append({
                'tool': Tool.RECTANGLE,
                'color': self.current_color,
                'size': self.brush_size,
                'rect': rect
            })
            
        elif self.current_tool == Tool.CIRCLE:
            radius = int(math.sqrt((end[0] - start[0])**2 + (end[1] - start[1])**2))
            if radius > 0:
                pygame.draw.circle(self.canvas, self.current_color, start, radius, self.brush_size)
                self.strokes.append({
                    'tool': Tool.CIRCLE,
                    'color': self.current_color,
                    'size': self.brush_size,
                    'center': start,
                    'radius': radius
                })
    
    def flood_fill(self, pos):
        target_color = self.canvas.get_at(pos)[:3]
        if target_color == self.current_color:
            return
        
        pixels = pygame.surfarray.pixels3d(self.canvas)
        width, height = self.canvas.get_size()
        
        stack = [pos]
        visited = set()
        
        while stack:
            x, y = stack.pop()
            if (x, y) in visited or x < 0 or y < 0 or x >= width or y >= height:
                continue
                
            if tuple(pixels[x][y]) != target_color:
                continue
                
            pixels[x][y] = self.current_color
            visited.add((x, y))
            
            stack.extend([(x+1, y), (x-1, y), (x, y+1), (x, y-1)])
        
        del pixels
        self.save_state()
    
    def check_color_palette(self, pos):
        palette_y = WINDOW_HEIGHT - COLOR_PALETTE_HEIGHT + 20
        palette_x = 20
        color_size = 50
        
        for i, color in enumerate(self.color_palette):
            x = palette_x + (i % 6) * (color_size + 10)
            y = palette_y + (i // 6) * (color_size + 10)
            rect = pygame.Rect(x, y, color_size, color_size)
            
            if rect.collidepoint(pos):
                self.current_color = color
                return True
        return False
    
    def update_brush_size(self, pos):
        x = max(self.brush_slider_rect.x, min(pos[0], self.brush_slider_rect.right))
        self.brush_size = max(1, min(10, int((x - self.brush_slider_rect.x) / 18) + 1))
        self.brush_slider_handle.x = self.brush_slider_rect.x + (self.brush_size - 1) * 18
    
    def clear_canvas(self):
        self.canvas.fill(WHITE)
        self.strokes = []
        self.save_state()
    
    def save_state(self):
        self.history = self.history[:self.history_index + 1]
        self.history.append(self.canvas.copy())
        self.stroke_history = self.stroke_history[:self.history_index + 1]
        self.stroke_history.append(self.strokes.copy())
        self.history_index += 1
        
        # Limit history size
        if len(self.history) > 50:
            self.history.pop(0)
            self.stroke_history.pop(0)
            self.history_index -= 1
    
    def undo(self):
        if self.history_index > 0:
            self.history_index -= 1
            self.canvas = self.history[self.history_index].copy()
            self.strokes = self.stroke_history[self.history_index].copy()
    
    def export_svg(self):
        output_dir = Path("exports")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        svg_path = output_dir / "asset.svg"
        
        root = ET.Element('svg', {
            'xmlns': 'http://www.w3.org/2000/svg',
            'width': str(CANVAS_WIDTH),
            'height': str(CANVAS_HEIGHT),
            'viewBox': f'0 0 {CANVAS_WIDTH} {CANVAS_HEIGHT}'
        })
        
        # Add white background
        ET.SubElement(root, 'rect', {
            'width': str(CANVAS_WIDTH),
            'height': str(CANVAS_HEIGHT),
            'fill': 'white'
        })
        
        # Convert strokes to SVG elements
        for stroke in self.strokes:
            color = f'rgb({stroke["color"][0]},{stroke["color"][1]},{stroke["color"][2]})'
            
            if stroke['tool'] in [Tool.BRUSH, Tool.ERASER]:
                if len(stroke['points']) > 1:
                    points_str = ' '.join([f'{p[0]},{p[1]}' for p in stroke['points']])
                    ET.SubElement(root, 'polyline', {
                        'points': points_str,
                        'fill': 'none',
                        'stroke': color,
                        'stroke-width': str(stroke['size']),
                        'stroke-linecap': 'round',
                        'stroke-linejoin': 'round'
                    })
                    
            elif stroke['tool'] == Tool.LINE:
                ET.SubElement(root, 'line', {
                    'x1': str(stroke['points'][0][0]),
                    'y1': str(stroke['points'][0][1]),
                    'x2': str(stroke['points'][1][0]),
                    'y2': str(stroke['points'][1][1]),
                    'stroke': color,
                    'stroke-width': str(stroke['size']),
                    'stroke-linecap': 'round'
                })
                
            elif stroke['tool'] == Tool.RECTANGLE:
                rect = stroke['rect']
                ET.SubElement(root, 'rect', {
                    'x': str(rect.x),
                    'y': str(rect.y),
                    'width': str(rect.width),
                    'height': str(rect.height),
                    'fill': 'none',
                    'stroke': color,
                    'stroke-width': str(stroke['size'])
                })
                
            elif stroke['tool'] == Tool.CIRCLE:
                ET.SubElement(root, 'circle', {
                    'cx': str(stroke['center'][0]),
                    'cy': str(stroke['center'][1]),
                    'r': str(stroke['radius']),
                    'fill': 'none',
                    'stroke': color,
                    'stroke-width': str(stroke['size'])
                })
        
        tree = ET.ElementTree(root)
        ET.indent(tree, space='  ')
        tree.write(svg_path, encoding='utf-8', xml_declaration=True)
        
        print(f"SVG exported to: {svg_path}")
    
    def render(self):
        self.screen.fill(LIGHT_GRAY)
        
        # Draw canvas
        self.screen.blit(self.canvas, self.canvas_rect)
        pygame.draw.rect(self.screen, BLACK, self.canvas_rect, 2)
        
        # Draw preview for shapes
        if self.drawing and self.current_tool in [Tool.LINE, Tool.RECTANGLE, Tool.CIRCLE]:
            mouse_pos = pygame.mouse.get_pos()
            if self.canvas_rect.collidepoint(mouse_pos):
                preview_surface = self.canvas.copy()
                end_pos = (mouse_pos[0] - self.canvas_rect.x, 
                         mouse_pos[1] - self.canvas_rect.y)
                
                if self.current_tool == Tool.LINE:
                    pygame.draw.line(preview_surface, self.current_color, 
                                   self.start_pos, end_pos, self.brush_size)
                elif self.current_tool == Tool.RECTANGLE:
                    rect = pygame.Rect(min(self.start_pos[0], end_pos[0]), 
                                     min(self.start_pos[1], end_pos[1]),
                                     abs(end_pos[0] - self.start_pos[0]), 
                                     abs(end_pos[1] - self.start_pos[1]))
                    pygame.draw.rect(preview_surface, self.current_color, rect, self.brush_size)
                elif self.current_tool == Tool.CIRCLE:
                    radius = int(math.sqrt((end_pos[0] - self.start_pos[0])**2 + 
                                         (end_pos[1] - self.start_pos[1])**2))
                    if radius > 0:
                        pygame.draw.circle(preview_surface, self.current_color, 
                                         self.start_pos, radius, self.brush_size)
                
                self.screen.blit(preview_surface, self.canvas_rect)
        
        # Draw toolbar
        toolbar_x = CANVAS_WIDTH + 40
        font = pygame.font.Font(None, 28)
        small_font = pygame.font.Font(None, 24)
        
        # Tool buttons
        for tool, rect in self.tool_buttons.items():
            color = BLUE if tool == self.current_tool else GRAY
            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, BLACK, rect, 2)
            
            text = font.render(tool.capitalize(), True, BLACK)
            text_rect = text.get_rect(center=rect.center)
            self.screen.blit(text, text_rect)
        
        # Control buttons
        pygame.draw.rect(self.screen, GRAY, self.clear_button)
        pygame.draw.rect(self.screen, BLACK, self.clear_button, 2)
        text = small_font.render("Clear", True, BLACK)
        self.screen.blit(text, (self.clear_button.x + 20, self.clear_button.y + 8))
        
        pygame.draw.rect(self.screen, GRAY, self.undo_button)
        pygame.draw.rect(self.screen, BLACK, self.undo_button, 2)
        text = small_font.render("Undo", True, BLACK)
        self.screen.blit(text, (self.undo_button.x + 20, self.undo_button.y + 8))
        
        pygame.draw.rect(self.screen, BLUE, self.export_button)
        pygame.draw.rect(self.screen, BLACK, self.export_button, 2)
        text = font.render("Export SVG", True, BLACK)
        text_rect = text.get_rect(center=self.export_button.center)
        self.screen.blit(text, text_rect)
        
        # Brush size slider
        label = small_font.render(f"Brush Size: {self.brush_size}", True, BLACK)
        self.screen.blit(label, (toolbar_x, 455))
        pygame.draw.rect(self.screen, GRAY, self.brush_slider_rect)
        pygame.draw.rect(self.screen, BLACK, self.brush_slider_rect, 2)
        pygame.draw.rect(self.screen, BLUE, self.brush_slider_handle)
        
        # Current color indicator
        color_rect = pygame.Rect(toolbar_x, 520, 180, 50)
        pygame.draw.rect(self.screen, self.current_color, color_rect)
        pygame.draw.rect(self.screen, BLACK, color_rect, 2)
        color_label = small_font.render("Current Color", True, BLACK)
        self.screen.blit(color_label, (toolbar_x, 575))
        
        # Color palette
        palette_y = WINDOW_HEIGHT - COLOR_PALETTE_HEIGHT + 20
        palette_x = 20
        color_size = 50
        
        palette_label = font.render("Color Palette", True, BLACK)
        self.screen.blit(palette_label, (palette_x, palette_y - 30))
        
        for i, color in enumerate(self.color_palette):
            x = palette_x + (i % 6) * (color_size + 10)
            y = palette_y + (i // 6) * (color_size + 10)
            rect = pygame.Rect(x, y, color_size, color_size)
            pygame.draw.rect(self.screen, color, rect)
            pygame.draw.rect(self.screen, BLACK, rect, 2)
            
            if color == self.current_color:
                pygame.draw.rect(self.screen, BLUE, rect, 4)
        
        pygame.display.flip()
    
    def run(self):
        running = True
        self.dragging_slider = False
        
        while running:
            running = self.handle_events()
            self.render()
            self.clock.tick(60)
        
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    app = DrawingApp()
    app.run()