import pygame
import sys
import math
import json
from pathlib import Path
import xml.etree.ElementTree as ET

# Initialize Pygame
pygame.init()

# Constants
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 800
CANVAS_WIDTH = 800
CANVAS_HEIGHT = 600
TOOLBAR_WIDTH = 200
AI_PANEL_WIDTH = 380
COLOR_PALETTE_HEIGHT = 100

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (200, 200, 200)
DARK_GRAY = (100, 100, 100)
LIGHT_GRAY = (230, 230, 230)
BLUE = (0, 120, 215)
GREEN = (0, 180, 100)

class Tool:
    BRUSH = "brush"
    LINE = "line"
    RECTANGLE = "rectangle"
    CIRCLE = "circle"
    ERASER = "eraser"
    FILL = "fill"

class DrawingApp:
    def __init__(self):
        self.window_width = WINDOW_WIDTH
        self.window_height = WINDOW_HEIGHT
        self.fullscreen = False
        self.previous_window_size = (WINDOW_WIDTH, WINDOW_HEIGHT)
        self.screen = pygame.display.set_mode(
            (self.window_width, self.window_height), pygame.RESIZABLE
        )
        pygame.display.set_caption("Professional Asset Creator with AI Generation")
        self.clock = pygame.time.Clock()
        self.canvas_scale = 1.0
        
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
        
        # AI Generation state
        self.ai_prompt = ""
        self.ai_generating = False
        self.ai_status = "Ready"
        self.prompt_input_active = False
        self.dragging_slider = False

        # Color palette
        self.color_palette = [
            BLACK, WHITE, (255, 0, 0), (0, 255, 0), (0, 0, 255),
            (255, 255, 0), (255, 0, 255), (0, 255, 255),
            (128, 0, 0), (0, 128, 0), (0, 0, 128), (128, 128, 128)
        ]
        
        # UI elements
        self.setup_ui()
        self.update_layout()
        
    def setup_ui(self):
        # Tool buttons (positions updated dynamically)
        self.tool_buttons = {
            Tool.BRUSH: pygame.Rect(0, 0, 0, 0),
            Tool.LINE: pygame.Rect(0, 0, 0, 0),
            Tool.RECTANGLE: pygame.Rect(0, 0, 0, 0),
            Tool.CIRCLE: pygame.Rect(0, 0, 0, 0),
            Tool.ERASER: pygame.Rect(0, 0, 0, 0),
            Tool.FILL: pygame.Rect(0, 0, 0, 0),
        }
        
        # Control buttons
        self.clear_button = pygame.Rect(0, 0, 0, 0)
        self.undo_button = pygame.Rect(0, 0, 0, 0)
        self.export_button = pygame.Rect(0, 0, 0, 0)
        
        # Brush size slider
        self.brush_slider_rect = pygame.Rect(0, 0, 0, 0)
        self.brush_slider_handle = pygame.Rect(0, 0, 0, 0)
        
        # AI Panel elements
        self.ai_prompt_box = pygame.Rect(0, 0, 0, 0)
        self.ai_generate_button = pygame.Rect(0, 0, 0, 0)
        self.ai_preset_buttons = [
            {"rect": pygame.Rect(0, 0, 0, 0), "prompt": "simple icon of a house"},
            {"rect": pygame.Rect(0, 0, 0, 0), "prompt": "minimalist tree"},
            {"rect": pygame.Rect(0, 0, 0, 0), "prompt": "geometric star"},
            {"rect": pygame.Rect(0, 0, 0, 0), "prompt": "abstract waves"},
            {"rect": pygame.Rect(0, 0, 0, 0), "prompt": "simple cloud"},
            {"rect": pygame.Rect(0, 0, 0, 0), "prompt": "mountain silhouette"},
        ]
        
        self.ai_load_canvas_button = pygame.Rect(0, 0, 0, 0)
        self.ai_clear_button = pygame.Rect(0, 0, 0, 0)
        self.status_rect = pygame.Rect(0, 0, 0, 0)
        self.color_swatches = []
        self.palette_label_pos = (0, 0)
    
    def update_layout(self):
        margin = 20
        available_horizontal = max(400, self.window_width - margin * 2)
        toolbar_width = max(180, int(available_horizontal * 0.15))
        ai_panel_width = max(300, int(available_horizontal * 0.28))
        min_canvas_display = 220
        min_ai_width = 240
        min_toolbar_width = 150
        
        available_width = self.window_width - (toolbar_width + ai_panel_width + margin * 4)
        if available_width < min_canvas_display:
            deficit = min_canvas_display - available_width
            reducible_ai = max(0, ai_panel_width - min_ai_width)
            reduce_ai = min(deficit, reducible_ai)
            ai_panel_width -= reduce_ai
            deficit -= reduce_ai
            
            reducible_toolbar = max(0, toolbar_width - min_toolbar_width)
            reduce_toolbar = min(deficit, reducible_toolbar)
            toolbar_width -= reduce_toolbar
            deficit -= reduce_toolbar
            
            available_width = self.window_width - (toolbar_width + ai_panel_width + margin * 4)
        
        available_width = max(120, available_width)
        palette_reserved = COLOR_PALETTE_HEIGHT + 2 * margin
        available_height = max(180, self.window_height - palette_reserved - margin * 2)
        
        canvas_scale_w = available_width / CANVAS_WIDTH
        canvas_scale_h = available_height / CANVAS_HEIGHT
        self.canvas_scale = min(canvas_scale_w, canvas_scale_h)
        if self.canvas_scale <= 0:
            self.canvas_scale = 0.1
        self.canvas_scale = min(self.canvas_scale, 2.5)
        
        display_width = max(50, int(CANVAS_WIDTH * self.canvas_scale))
        display_height = max(50, int(CANVAS_HEIGHT * self.canvas_scale))
        self.canvas_rect = pygame.Rect(margin, margin, display_width, display_height)
        
        toolbar_x = self.canvas_rect.right + margin
        button_height = 40
        spacing = 10
        for index, tool in enumerate(self.tool_buttons.keys()):
            self.tool_buttons[tool].update(
                toolbar_x, margin + index * (button_height + spacing), toolbar_width, button_height
            )
        
        control_y = max(margin, self.canvas_rect.bottom - 220)
        self.clear_button.update(toolbar_x, control_y, toolbar_width // 2 - 5, 35)
        self.undo_button.update(self.clear_button.right + 10, self.clear_button.y, toolbar_width // 2 - 5, 35)
        self.export_button.update(toolbar_x, self.clear_button.bottom + 15, toolbar_width, 40)
        
        slider_y = self.export_button.bottom + 40
        self.brush_slider_rect.update(toolbar_x, slider_y, toolbar_width, 20)
        handle_x = self.brush_slider_rect.x + int(
            (self.brush_size - 1) / 9 * (self.brush_slider_rect.width - 15)
        )
        self.brush_slider_handle.update(handle_x, slider_y - 5, 15, 30)
        
        color_preview_y = self.brush_slider_rect.bottom + 25
        self.color_preview_rect = pygame.Rect(toolbar_x, color_preview_y, toolbar_width, 50)
        
        ai_panel_x = toolbar_x + toolbar_width + margin
        self.ai_prompt_box.update(ai_panel_x, margin + 60, ai_panel_width, 110)
        self.ai_generate_button.update(ai_panel_x, self.ai_prompt_box.bottom + 15, ai_panel_width, 50)
        
        preset_width = (ai_panel_width - 20) // 2
        preset_height = 45
        preset_start_y = self.ai_generate_button.bottom + 15
        for idx, preset in enumerate(self.ai_preset_buttons):
            col = idx % 2
            row = idx // 2
            x = ai_panel_x + col * (preset_width + 20)
            y = preset_start_y + row * (preset_height + 10)
            preset["rect"].update(x, y, preset_width, preset_height)
        
        buttons_base_y = self.ai_preset_buttons[-1]["rect"].bottom + 15
        self.ai_load_canvas_button.update(ai_panel_x, buttons_base_y, ai_panel_width, 45)
        self.ai_clear_button.update(ai_panel_x, self.ai_load_canvas_button.bottom + 10, ai_panel_width, 45)
        self.status_rect.update(ai_panel_x, self.ai_clear_button.bottom + 15, ai_panel_width, 70)
        
        color_size = 50
        palette_cols = max(1, min(len(self.color_palette), self.window_width // (color_size + 15)))
        palette_cols = min(palette_cols, len(self.color_palette))
        palette_rows = math.ceil(len(self.color_palette) / palette_cols)
        palette_width = palette_cols * (color_size + 10) - 10
        palette_x = max(margin, (self.window_width - palette_width) // 2)
        palette_y = self.window_height - (palette_rows * (color_size + 10)) - margin
        palette_y = max(self.canvas_rect.bottom + 30, palette_y)
        self.palette_label_pos = (palette_x, palette_y - 30)
        
        self.color_swatches = []
        for i, color in enumerate(self.color_palette):
            col = i % palette_cols
            row = i // palette_cols
            x = palette_x + col * (color_size + 10)
            y = palette_y + row * (color_size + 10)
            self.color_swatches.append((pygame.Rect(x, y, color_size, color_size), color))
    
    def resize_window(self, width, height):
        if self.fullscreen:
            return
        self.window_width = max(500, width)
        self.window_height = max(500, height)
        self.screen = pygame.display.set_mode(
            (self.window_width, self.window_height), pygame.RESIZABLE
        )
        self.update_layout()
    
    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.previous_window_size = (self.window_width, self.window_height)
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
            info = pygame.display.Info()
            self.window_width = info.current_w
            self.window_height = info.current_h
        else:
            width, height = self.previous_window_size
            self.screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
            self.window_width, self.window_height = width, height
        self.update_layout()
    
    def get_canvas_pos(self, pos):
        if not self.canvas_rect.collidepoint(pos):
            return None
        rel_x = (pos[0] - self.canvas_rect.x) / self.canvas_scale
        rel_y = (pos[1] - self.canvas_rect.y) / self.canvas_scale
        width, height = self.canvas.get_size()
        rel_x = max(0, min(width - 1, int(round(rel_x))))
        rel_y = max(0, min(height - 1, int(round(rel_y))))
        return (rel_x, rel_y)
    
    def wrap_text(self, text, font, max_width):
        if not text:
            return []
        words = text.replace("\n", " \n ").split()
        lines = []
        current = ""
        for word in words:
            if word == "\n":
                if current:
                    lines.append(current)
                    current = ""
                continue
            tentative = word if not current else f"{current} {word}"
            if font.size(tentative)[0] <= max_width or not current:
                current = tentative
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        return lines
    
    def draw_wrapped_text(self, surface, text, font, color, rect, center=False, max_lines=None):
        lines = self.wrap_text(text, font, rect.width)
        if max_lines is not None:
            lines = lines[:max_lines]
        if not lines:
            lines = [""]
        line_height = font.get_linesize()
        if center:
            total_height = len(lines) * line_height
            y = rect.y + max(0, (rect.height - total_height) // 2)
        else:
            y = rect.y
        for line in lines:
            text_surface = font.render(line, True, color)
            text_rect = text_surface.get_rect()
            if center:
                text_rect.centerx = rect.centerx
            else:
                text_rect.x = rect.x
            text_rect.y = y
            surface.blit(text_surface, text_rect)
            y += line_height
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            elif event.type == pygame.VIDEORESIZE:
                if not self.fullscreen:
                    self.resize_window(event.w, event.h)
                continue

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    mouse_pos = event.pos

                    # Check AI prompt input box
                    if self.ai_prompt_box.collidepoint(mouse_pos):
                        self.prompt_input_active = True
                    else:
                        self.prompt_input_active = False
                    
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
                    
                    # Check AI buttons
                    elif self.ai_generate_button.collidepoint(mouse_pos) and not self.ai_generating:
                        self.generate_ai_svg()
                    elif self.ai_load_canvas_button.collidepoint(mouse_pos):
                        self.load_ai_to_canvas()
                    elif self.ai_clear_button.collidepoint(mouse_pos):
                        self.clear_ai_generation()

                    # Check AI preset buttons
                    for preset in self.ai_preset_buttons:
                        if preset["rect"].collidepoint(mouse_pos):
                            self.ai_prompt = preset["prompt"]

                    # Check color palette
                    if self.check_color_palette(mouse_pos):
                        pass

                    # Check brush size slider
                    elif self.brush_slider_rect.collidepoint(mouse_pos):
                        self.dragging_slider = True
                        self.update_brush_size(mouse_pos)

                    # Start drawing on canvas
                    else:
                        canvas_pos = self.get_canvas_pos(mouse_pos)
                        if canvas_pos:
                            if self.current_tool == Tool.FILL:
                                self.flood_fill(canvas_pos)
                            else:
                                self.drawing = True
                                self.start_pos = canvas_pos
                                self.last_pos = canvas_pos

                                if self.current_tool == Tool.BRUSH or self.current_tool == Tool.ERASER:
                                    self.current_stroke = {
                                        'tool': self.current_tool,
                                        'color': self.current_color if self.current_tool == Tool.BRUSH else WHITE,
                                        'size': self.brush_size,
                                        'points': [canvas_pos]
                                    }

            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    if self.drawing:
                        if self.current_tool in [Tool.LINE, Tool.RECTANGLE, Tool.CIRCLE]:
                            end_pos = self.get_canvas_pos(event.pos)
                            if end_pos:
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

                if self.drawing:
                    canvas_pos = self.get_canvas_pos(event.pos)
                    if not canvas_pos:
                        continue

                    if self.current_tool == Tool.BRUSH:
                        self.draw_brush(self.last_pos, canvas_pos)
                        self.current_stroke['points'].append(canvas_pos)
                    elif self.current_tool == Tool.ERASER:
                        self.draw_eraser(self.last_pos, canvas_pos)
                        self.current_stroke['points'].append(canvas_pos)
                    
                    self.last_pos = canvas_pos

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11 or (
                    event.key == pygame.K_RETURN and pygame.key.get_mods() & pygame.KMOD_ALT
                ):
                    self.toggle_fullscreen()
                    continue
                
                if self.prompt_input_active:
                    if event.key == pygame.K_RETURN:
                        self.generate_ai_svg()
                        self.prompt_input_active = False
                    elif event.key == pygame.K_BACKSPACE:
                        self.ai_prompt = self.ai_prompt[:-1]
                    elif event.key == pygame.K_ESCAPE:
                        self.prompt_input_active = False
                    elif len(self.ai_prompt) < 200:
                        self.ai_prompt += event.unicode
                else:
                    if event.key == pygame.K_z and pygame.key.get_mods() & pygame.KMOD_CTRL:
                        self.undo()
                    elif event.key == pygame.K_s and pygame.key.get_mods() & pygame.KMOD_CTRL:
                        self.export_svg()
                    
        return True
    
    def generate_ai_svg(self):
        if not self.ai_prompt.strip():
            self.ai_status = "Please enter a prompt"
            return
        
        self.ai_generating = True
        self.ai_status = "Generating SVG..."
        
        # Simulate AI generation by creating programmatic SVG
        # In a real implementation, this would call an AI API
        self.create_procedural_svg(self.ai_prompt)
        
        self.ai_generating = False
        self.ai_status = "Generated! Click 'Load to Canvas' to use"
    
    def create_procedural_svg(self, prompt):
        # Create a procedural SVG based on keywords in the prompt
        output_dir = Path("exports")
        output_dir.mkdir(parents=True, exist_ok=True)
        svg_path = output_dir / "ai_generated.svg"
        
        root = ET.Element('svg', {
            'xmlns': 'http://www.w3.org/2000/svg',
            'width': str(CANVAS_WIDTH),
            'height': str(CANVAS_HEIGHT),
            'viewBox': f'0 0 {CANVAS_WIDTH} {CANVAS_HEIGHT}'
        })
        
        # Background
        ET.SubElement(root, 'rect', {
            'width': str(CANVAS_WIDTH),
            'height': str(CANVAS_HEIGHT),
            'fill': 'white'
        })
        
        prompt_lower = prompt.lower()
        
        # Generate based on keywords
        if "house" in prompt_lower or "home" in prompt_lower:
            self.generate_house_svg(root)
        elif "tree" in prompt_lower:
            self.generate_tree_svg(root)
        elif "star" in prompt_lower:
            self.generate_star_svg(root)
        elif "wave" in prompt_lower:
            self.generate_waves_svg(root)
        elif "cloud" in prompt_lower:
            self.generate_cloud_svg(root)
        elif "mountain" in prompt_lower:
            self.generate_mountain_svg(root)
        else:
            self.generate_abstract_svg(root)
        
        tree = ET.ElementTree(root)
        ET.indent(tree, space='  ')
        tree.write(svg_path, encoding='utf-8', xml_declaration=True)
        
        self.current_ai_svg = svg_path
    
    def generate_house_svg(self, root):
        g = ET.SubElement(root, 'g', {'transform': 'translate(300, 200)'})
        ET.SubElement(g, 'rect', {'x': '0', 'y': '100', 'width': '200', 'height': '150', 
                                   'fill': 'none', 'stroke': 'black', 'stroke-width': '3'})
        ET.SubElement(g, 'polygon', {'points': '0,100 100,30 200,100', 
                                      'fill': 'none', 'stroke': 'black', 'stroke-width': '3'})
        ET.SubElement(g, 'rect', {'x': '70', 'y': '170', 'width': '60', 'height': '80', 
                                   'fill': 'none', 'stroke': 'black', 'stroke-width': '3'})
        ET.SubElement(g, 'rect', {'x': '30', 'y': '130', 'width': '40', 'height': '40', 
                                   'fill': 'none', 'stroke': 'black', 'stroke-width': '2'})
    
    def generate_tree_svg(self, root):
        g = ET.SubElement(root, 'g', {'transform': 'translate(350, 150)'})
        ET.SubElement(g, 'rect', {'x': '45', 'y': '200', 'width': '20', 'height': '100', 
                                   'fill': 'none', 'stroke': 'black', 'stroke-width': '3'})
        ET.SubElement(g, 'circle', {'cx': '55', 'cy': '150', 'r': '80', 
                                     'fill': 'none', 'stroke': 'black', 'stroke-width': '3'})
        ET.SubElement(g, 'circle', {'cx': '55', 'cy': '100', 'r': '60', 
                                     'fill': 'none', 'stroke': 'black', 'stroke-width': '2'})
    
    def generate_star_svg(self, root):
        cx, cy = 400, 300
        outer_r, inner_r = 100, 40
        points = []
        for i in range(10):
            angle = (i * 36 - 90) * math.pi / 180
            r = outer_r if i % 2 == 0 else inner_r
            x = cx + r * math.cos(angle)
            y = cy + r * math.sin(angle)
            points.append(f"{x},{y}")
        
        ET.SubElement(root, 'polygon', {
            'points': ' '.join(points),
            'fill': 'none',
            'stroke': 'black',
            'stroke-width': '3'
        })
    
    def generate_waves_svg(self, root):
        path_data = "M 50 300 Q 150 250, 250 300 T 450 300 T 650 300 T 850 300"
        ET.SubElement(root, 'path', {
            'd': path_data,
            'fill': 'none',
            'stroke': 'black',
            'stroke-width': '3'
        })
        
        path_data2 = "M 50 350 Q 150 300, 250 350 T 450 350 T 650 350 T 850 350"
        ET.SubElement(root, 'path', {
            'd': path_data2,
            'fill': 'none',
            'stroke': 'black',
            'stroke-width': '2'
        })
    
    def generate_cloud_svg(self, root):
        g = ET.SubElement(root, 'g', {'transform': 'translate(300, 200)'})
        ET.SubElement(g, 'circle', {'cx': '50', 'cy': '50', 'r': '40', 
                                     'fill': 'none', 'stroke': 'black', 'stroke-width': '2'})
        ET.SubElement(g, 'circle', {'cx': '100', 'cy': '40', 'r': '50', 
                                     'fill': 'none', 'stroke': 'black', 'stroke-width': '2'})
        ET.SubElement(g, 'circle', {'cx': '150', 'cy': '50', 'r': '40', 
                                     'fill': 'none', 'stroke': 'black', 'stroke-width': '2'})
        ET.SubElement(g, 'ellipse', {'cx': '100', 'cy': '60', 'rx': '80', 'ry': '30', 
                                      'fill': 'none', 'stroke': 'black', 'stroke-width': '2'})
    
    def generate_mountain_svg(self, root):
        points1 = "100,500 250,200 400,500"
        ET.SubElement(root, 'polygon', {
            'points': points1,
            'fill': 'none',
            'stroke': 'black',
            'stroke-width': '3'
        })
        
        points2 = "300,500 450,250 600,500"
        ET.SubElement(root, 'polygon', {
            'points': points2,
            'fill': 'none',
            'stroke': 'black',
            'stroke-width': '3'
        })
    
    def generate_abstract_svg(self, root):
        import random
        random.seed(hash(self.ai_prompt))
        
        for _ in range(5):
            x = random.randint(100, 700)
            y = random.randint(100, 500)
            r = random.randint(30, 80)
            ET.SubElement(root, 'circle', {
                'cx': str(x),
                'cy': str(y),
                'r': str(r),
                'fill': 'none',
                'stroke': 'black',
                'stroke-width': '2'
            })
    
    def load_ai_to_canvas(self):
        if hasattr(self, 'current_ai_svg') and self.current_ai_svg.exists():
            try:
                from PIL import Image
                import cairosvg
                import io
                
                png_data = cairosvg.svg2png(url=str(self.current_ai_svg))
                image = Image.open(io.BytesIO(png_data))
                
                mode = image.mode
                size = image.size
                data = image.tobytes()
                
                py_image = pygame.image.fromstring(data, size, mode)
                self.canvas.blit(py_image, (0, 0))
                self.save_state()
                self.ai_status = "Loaded to canvas!"
            except ImportError:
                self.ai_status = "Install PIL and cairosvg to load SVG"
            except Exception as e:
                self.ai_status = f"Error loading: {str(e)[:30]}"
        else:
            self.ai_status = "No AI generation to load"
    
    def clear_ai_generation(self):
        self.ai_prompt = ""
        self.ai_status = "Ready"
        if hasattr(self, 'current_ai_svg'):
            delattr(self, 'current_ai_svg')
    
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
        for rect, color in self.color_swatches:
            if rect.collidepoint(pos):
                self.current_color = color
                return True
        return False
    
    def update_brush_size(self, pos):
        slider_start = self.brush_slider_rect.x
        slider_end = self.brush_slider_rect.right - self.brush_slider_handle.width
        x = max(slider_start, min(pos[0] - self.brush_slider_handle.width // 2, slider_end))
        slider_range = max(1, slider_end - slider_start)
        ratio = (x - slider_start) / slider_range
        self.brush_size = max(1, min(10, int(round(ratio * 9)) + 1))
        handle_offset = int((self.brush_size - 1) / 9 * slider_range)
        self.brush_slider_handle.x = slider_start + handle_offset
    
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
        
        ET.SubElement(root, 'rect', {
            'width': str(CANVAS_WIDTH),
            'height': str(CANVAS_HEIGHT),
            'fill': 'white'
        })
        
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
        
        display_surface = self.canvas
        if self.drawing and self.current_tool in [Tool.LINE, Tool.RECTANGLE, Tool.CIRCLE]:
            mouse_pos = pygame.mouse.get_pos()
            canvas_mouse_pos = self.get_canvas_pos(mouse_pos)
            if canvas_mouse_pos:
                preview_surface = self.canvas.copy()
                end_pos = canvas_mouse_pos
                
                if self.current_tool == Tool.LINE:
                    pygame.draw.line(preview_surface, self.current_color,
                                     self.start_pos, end_pos, self.brush_size)
                elif self.current_tool == Tool.RECTANGLE:
                    rect = pygame.Rect(
                        min(self.start_pos[0], end_pos[0]),
                        min(self.start_pos[1], end_pos[1]),
                        abs(end_pos[0] - self.start_pos[0]),
                        abs(end_pos[1] - self.start_pos[1]),
                    )
                    pygame.draw.rect(preview_surface, self.current_color, rect, self.brush_size)
                elif self.current_tool == Tool.CIRCLE:
                    radius = int(
                        math.sqrt(
                            (end_pos[0] - self.start_pos[0]) ** 2
                            + (end_pos[1] - self.start_pos[1]) ** 2
                        )
                    )
                    if radius > 0:
                        pygame.draw.circle(
                            preview_surface, self.current_color, self.start_pos, radius, self.brush_size
                        )
                display_surface = preview_surface
        
        if (self.canvas_rect.size != self.canvas.get_size()) or display_surface is not self.canvas:
            blit_surface = display_surface
            if self.canvas_rect.size != display_surface.get_size():
                blit_surface = pygame.transform.smoothscale(display_surface, self.canvas_rect.size)
            self.screen.blit(blit_surface, self.canvas_rect)
        else:
            self.screen.blit(self.canvas, self.canvas_rect)
        pygame.draw.rect(self.screen, BLACK, self.canvas_rect, 2)
        
        toolbar_x = self.tool_buttons[Tool.BRUSH].x
        font = pygame.font.Font(None, 28)
        small_font = pygame.font.Font(None, 24)
        tiny_font = pygame.font.Font(None, 20)
        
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
        self.screen.blit(label, (self.brush_slider_rect.x, self.brush_slider_rect.y - 25))
        pygame.draw.rect(self.screen, GRAY, self.brush_slider_rect)
        pygame.draw.rect(self.screen, BLACK, self.brush_slider_rect, 2)
        pygame.draw.rect(self.screen, BLUE, self.brush_slider_handle)
        
        # Current color indicator
        pygame.draw.rect(self.screen, self.current_color, self.color_preview_rect)
        pygame.draw.rect(self.screen, BLACK, self.color_preview_rect, 2)
        color_label = small_font.render("Current Color", True, BLACK)
        self.screen.blit(color_label, (self.color_preview_rect.x, self.color_preview_rect.bottom + 5))
        
        # AI Generation Panel
        ai_panel_x = self.ai_prompt_box.x
        
        title = font.render("AI SVG Generator", True, BLACK)
        self.screen.blit(title, (ai_panel_x, 20))
        
        # Prompt input box
        prompt_color = BLUE if self.prompt_input_active else WHITE
        pygame.draw.rect(self.screen, prompt_color, self.ai_prompt_box)
        pygame.draw.rect(self.screen, BLACK, self.ai_prompt_box, 2)
        
        prompt_label = tiny_font.render("Enter prompt (click to type):", True, BLACK)
        self.screen.blit(prompt_label, (ai_panel_x, 60))
        
        text_rect = self.ai_prompt_box.inflate(-20, -20)
        self.draw_wrapped_text(self.screen, self.ai_prompt, tiny_font, BLACK, text_rect, max_lines=5)
        
        # Generate button
        gen_color = GREEN if not self.ai_generating else GRAY
        pygame.draw.rect(self.screen, gen_color, self.ai_generate_button)
        pygame.draw.rect(self.screen, BLACK, self.ai_generate_button, 2)
        gen_text = font.render("Generate SVG", True, BLACK)
        gen_rect = gen_text.get_rect(center=self.ai_generate_button.center)
        self.screen.blit(gen_text, gen_rect)
        
        # Preset buttons
        for preset in self.ai_preset_buttons:
            pygame.draw.rect(self.screen, GRAY, preset["rect"])
            pygame.draw.rect(self.screen, BLACK, preset["rect"], 2)
            self.draw_wrapped_text(
                self.screen,
                preset["prompt"],
                tiny_font,
                BLACK,
                preset["rect"].inflate(-10, -10),
                center=True,
                max_lines=2,
            )
        
        # Load and Clear buttons
        pygame.draw.rect(self.screen, GREEN, self.ai_load_canvas_button)
        pygame.draw.rect(self.screen, BLACK, self.ai_load_canvas_button, 2)
        load_text = small_font.render("Load to Canvas", True, BLACK)
        load_rect = load_text.get_rect(center=self.ai_load_canvas_button.center)
        self.screen.blit(load_text, load_rect)
        
        pygame.draw.rect(self.screen, GRAY, self.ai_clear_button)
        pygame.draw.rect(self.screen, BLACK, self.ai_clear_button, 2)
        clear_text = small_font.render("Clear Prompt", True, BLACK)
        clear_rect = clear_text.get_rect(center=self.ai_clear_button.center)
        self.screen.blit(clear_text, clear_rect)
        
        # Status
        status_box = self.status_rect.inflate(-10, -10)
        self.draw_wrapped_text(
            self.screen,
            f"Status: {self.ai_status}",
            tiny_font,
            BLACK,
            status_box,
        )
        
        # Color palette
        palette_label = font.render("Color Palette", True, BLACK)
        self.screen.blit(palette_label, self.palette_label_pos)
        
        for rect, color in self.color_swatches:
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
