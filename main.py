import tcod

from game import Game

def main():
    tileset = tcod.tileset.load_tilesheet("Taffer_20x20.png", 16, 16, tcod.tileset.CHARMAP_CP437)
    tcod.tileset.procedural_block_elements(tileset=tileset)
    root_console = tcod.console.Console(65, 30, order="F")

    game = Game(root_console)

    with tcod.context.new(console=root_console, tileset=tileset, title="Silk") as context:
        while True:  # Main loop
            for event in tcod.event.wait():  # Event loop, blocks until pending events exist
                match event:
                    case tcod.event.Quit():
                        raise SystemExit
                    case tcod.event.KeyDown(sym=tcod.event.KeySym.ESCAPE):
                        raise SystemExit
                    
                game.handle_events(event)
            
            root_console.clear()

            game.frame()

            context.present(root_console)  # Render the console to the window and show it

if __name__ == "__main__":
    main()
