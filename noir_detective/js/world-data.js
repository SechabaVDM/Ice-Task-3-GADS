const WORLD = {
  id: "phantom_city",
  title: "Phantom City",
  intro:
    "Rain never stops in this district. Five souls died ugly. Their ghosts linger — but they can only speak of how they fell.",
  tile_size: 32,
  map_width: 30,
  map_height: 20,
  player_spawn: [2, 10],
  ollama_model: "llama3.2",
  tiles: [
    "##############################",
    "#............#...............#",
    "#..BBBB......#......WWWW.....#",
    "#............+...............#",
    "#..####......#......####.....#",
    "#............#...............#",
    "#.................DDDD.......#",
    "#..AAAA......#...............#",
    "#............#......####.....#",
    "#............+...............#",
    "#..CCCC......#......PPPP.....#",
    "#............#...............#",
    "#............#...............#",
    "#..####..########..####..####",
    "#........#......#...........#",
    "#........#..HH..#...........#",
    "#........#......#...........#",
    "#........########...........#",
    "#...........................#",
    "##############################",
  ],
  bodies: [
    {
      id: "victor_hale",
      name: "Victor Hale",
      position: [7, 3],
      zone: "The Velvet Mirage office",
      death_canon:
        "Shot once through the heart with a .38 in his locked office above the club. The safe was open. Time of death near midnight.",
      examine_text:
        "A nightclub kingpin. Powder burns on his shirt. The smell of cheap whiskey and expensive regret.",
    },
    {
      id: "lily_cross",
      name: "Lily Cross",
      position: [22, 4],
      zone: "Warehouse district",
      death_canon:
        "Strangled with a shipping rope among crates. Fingernails torn on wood. She was stealing ledgers for a reporter.",
      examine_text:
        "Her throat bears rope burns. A reporter's card sticks out of her coat.",
    },
    {
      id: "adrian_cross",
      name: "Adrian Cross",
      position: [24, 10],
      zone: "Print shop floor",
      death_canon:
        "Stabbed in the back with a monogrammed letter opener between the presses. He was about to publish a corruption list.",
      examine_text:
        "Ink and blood. A letter opener still in the wound — initials N.P. on the handle.",
    },
    {
      id: "dockhand_marco",
      name: "Marco Ruiz",
      position: [18, 7],
      zone: "North docks",
      death_canon:
        "Drowned in the harbor after being beaten; lungs full of water. He witnessed a smuggling handoff gone wrong.",
      examine_text:
        "Seaweed in his hair. Knuckles split. His boots are missing.",
    },
    {
      id: "helen_price",
      name: "Helen Price",
      position: [11, 15],
      zone: "Hotel room 4B",
      death_canon:
        "Poisoned with cyanide in her champagne glass. She was blackmailing a politician with photographs.",
      examine_text:
        "Crystal glass tipped over. Bitter almond trace. Polaroids scattered under the bed.",
    },
  ],
};
window.WORLD = WORLD;
