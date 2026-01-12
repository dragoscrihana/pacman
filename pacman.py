import pygame
from pygame.locals import *
import numpy as np
from random import randint

pygame.init()
clock = pygame.time.Clock()


# CONSTANTS
FPS = 60
VEL = 1

STOP = 0
UP = 1
DOWN = -1
LEFT = 2
RIGHT = -2
PORTAL = 3

PELLET = 1
POWERPELLET = 2

SCATTER = 0
CHASE = 1
FREIGHT = 2
SPAWN = 3
dt = clock.tick(30) / 1000.0

# SCREEN
ROWS = 36
COLS = 28
DIM = 16
TILEWIDTH = 16
TILEHEIGHT = 16
SCREENHEIGHT = ROWS*DIM
SCREENWIDTH = COLS*DIM

PacMan = 3
BLINKY = 4
PINKY = 5
INKY = 6
CLYDE = 7

SCORETXT = 0
LEVELTXT = 1
READYTXT = 2
PAUSETXT = 3
GAMEOVERTXT = 4
WINNER = 5


class Node(object):
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.neighbors = {UP: None, DOWN: None,
                          LEFT: None, RIGHT: None, PORTAL: None}
        self.access = {UP: [PacMan, BLINKY, PINKY, INKY, CLYDE],
                       DOWN: [PacMan, BLINKY, PINKY, INKY, CLYDE],
                       LEFT: [PacMan, BLINKY, PINKY, INKY, CLYDE],
                       RIGHT: [PacMan, BLINKY, PINKY, INKY, CLYDE]}

    def denyAccess(self, direction, entity):
        if entity.name in self.access[direction]:
            self.access[direction].remove(entity.name)

    def allowAccess(self, direction, entity):
        if entity.name not in self.access[direction]:
            self.access[direction].append(entity.name)

    def draw(self, screen):
        for n in self.neighbors.keys():
            if self.neighbors[n] is not None:
                line_start_x = self.x
                line_start_y = self.y
                line_end_x = self.neighbors[n].x
                line_end_y = self.neighbors[n].y
                pygame.draw.line(screen, (255, 255, 255),
                                 (line_start_x, line_start_y), (line_end_x, line_end_y), 4)
                pygame.draw.circle(screen, (255, 0, 0), (self.x, self.y), 12)


class NodeGroup(object):
    def __init__(self, level):
        self.nodeList = {}
        self.nodeSymbols = ['+', 'P', 'n']
        self.pathSymbols = ['.', '|', '-', 'p']
        data = self.readMazeFile(level)
        self.createNodeTable(data)
        self.connectHorizontally(data)
        self.connectVertically(data)
        self.homekey = None

    def readMazeFile(self, textfile):
        return np.loadtxt(textfile, dtype='<U1')

    def denyAccess(self, node, direction, entity):
        if node is not None:
            node.denyAccess(direction, entity)

    def allowAccess(self, node, direction, entity):
        if node is not None:
            node.allowAccess(direction, entity)

    def denyAccessList(self, node, direction, entities):
        for entity in entities:
            self.denyAccess(node, direction, entity)

    def allowAccessList(self, node, direction, entities):
        for entity in entities:
            self.allowAccess(node, direction, entity)

    def denyHomeAccess(self, entity):
        self.nodeList[self.homekey].denyAccess(DOWN, entity)

    def allowHomeAccess(self, entity):
        self.nodeList[self.homekey].allowAccess(DOWN, entity)

    def denyHomeAccessList(self, entities):
        for entity in entities:
            self.denyHomeAccess(entity)

    def allowHomeAccessList(self, entities):
        for entity in entities:
            self.allowHomeAccess(entity)

    def createHomeNodes(self, offset_x, offset_y):
        home = [['X', 'X', '+', 'X', 'X'],
                ['X', 'X', '.', 'X', 'X'],
                ['+', 'X', '.', 'X', '+'],
                ['+', '.', '+', '.', '+'],
                ['+', 'X', 'X', 'X', '+']]

        self.createNodeTable(home, offset_x, offset_y)
        self.connectHorizontally(home, offset_x, offset_y)
        self.connectVertically(home, offset_x, offset_y)
        self.homekey = (offset_x+2)*DIM, offset_y*DIM
        return self.homekey

    def connectHomeNodes(self, homekey, key, direction):
        self.nodeList[homekey].neighbors[direction] = self.nodeList[key]
        self.nodeList[key].neighbors[direction*-1] = self.nodeList[homekey]

    def create_portal(self, x, y, m, n):
        key1 = x*DIM, y*DIM
        key2 = m*DIM, n*DIM
        if key1 in self.nodeList.keys() and key2 in self.nodeList.keys():
            self.nodeList[key1].neighbors[PORTAL] = self.nodeList[key2]
            self.nodeList[key2].neighbors[PORTAL] = self.nodeList[key1]

    def connectVertically(self, data, offset_x=0, offset_y=0):
        for j in range(len(data[0])):
            key = None
            for i in range(len(data)):
                if data[i][j] in self.nodeSymbols:
                    if key is None:
                        key = (j+offset_x)*DIM, (i+offset_y)*DIM
                    else:
                        otherkey = (j+offset_x)*DIM, (i+offset_y)*DIM
                        self.nodeList[key].neighbors[DOWN] = self.nodeList[otherkey]
                        self.nodeList[otherkey].neighbors[UP] = self.nodeList[key]
                        key = otherkey
                elif data[i][j] not in self.pathSymbols:
                    key = None

    def connectHorizontally(self, data, offset_x=0, offset_y=0):
        for i in range(len(data)):
            key = None
            for j in range(len(data[0])):
                if data[i][j] in self.nodeSymbols:
                    if key is None:
                        key = (j+offset_x)*DIM, (i+offset_y)*DIM
                    else:
                        otherkey = (j+offset_x)*DIM, (i+offset_y)*DIM
                        self.nodeList[key].neighbors[RIGHT] = self.nodeList[otherkey]
                        self.nodeList[otherkey].neighbors[LEFT] = self.nodeList[key]
                        key = otherkey
                elif data[i][j] not in self.pathSymbols:
                    key = None

    def createNodeTable(self, data, offset_x=0, offset_y=0):
        for i in range(len(data)):
            for j in range(len(data[0])):
                if data[i][j] in self.nodeSymbols:
                    x = (j+offset_x)*DIM
                    y = (i+offset_y)*DIM
                    self.nodeList[(x, y)] = Node(x, y)

    def pacman_position(self):
        node = list(self.nodeList.values())
        return node[0]

    def draw(self, screen):
        for node in self.nodeList.values():
            node.draw(screen)


class PACMAN(object):
    def __init__(self, node):
        self.node = node
        self.x = self.node.x
        self.y = self.node.y
        self.directions_x = {STOP: 0, UP: 0, DOWN: 0,
                             LEFT: -1, RIGHT: 1}
        self.directions_y = {STOP: 0, UP: -1, DOWN: 1,
                             LEFT: 0, RIGHT: 0}

        self.collideRadius = 5
        self.target = node
        self.direction = LEFT
        self.speed = 0.9
        self.radius = 10
        self.color = (255, 255, 0)
        self.alive = True
        self.name = PacMan
        self.sprites = PacmanSprites(self)

    def reset(self, node):
        self.node = node
        self.target = node
        self.x = node.x
        self.y = node.y
        self.direction = LEFT
        self.alive = True
        self.image = self.sprites.getStartImage()
        self.sprites.reset()

    def die(self):
        self.alive = False
        self.direction = STOP

    def eatPellets(self, pelletList):
        for pellet in pelletList:
            if self.collideCheck(pellet):
                return pellet
        return None

    def collideGhost(self, ghost):
        return self.collideCheck(ghost)

    def collideCheck(self, other):
        d_x = self.x - other.x
        d_y = self.y - other.y
        dSquared = d_x**2+d_y**2
        rSquared = (other.radius+self.collideRadius)**2
        if dSquared <= rSquared:
            return True
        return False

    def oppositeDirection(self, direction):
        if direction is not STOP:
            if direction == self.direction * -1:
                return True
        return False

    def reverseDirection(self):
        self.direction *= -1
        aux = self.node
        self.node = self.target
        self.target = aux

    def keep_in_range(self):
        if self.target is not None:
            aux1_x = self.target.x-self.node.x
            aux1_y = self.target.y-self.node.y
            aux2_x = self.x-self.node.x
            aux2_y = self.y-self.node.y
            dist1 = aux1_x**2+aux1_y**2
            dist2 = aux2_x**2+aux2_y**2
            return dist2 >= dist1
        return False

    def get_pacman_direction(self):
        key_pressed = pygame.key.get_pressed()
        if key_pressed[pygame.K_UP]:
            return UP
        if key_pressed[pygame.K_DOWN]:
            return DOWN
        if key_pressed[pygame.K_LEFT]:
            return LEFT
        if key_pressed[pygame.K_RIGHT]:
            return RIGHT
        return STOP

    def update(self):
        self.sprites.update(dt)
        self.x += self.directions_x[self.direction]*self.speed
        self.y += self.directions_y[self.direction]*self.speed
        direction = self.get_pacman_direction()
        if self.keep_in_range():
            self.node = self.target
            if self.node.neighbors[PORTAL] is not None:
                self.node = self.node.neighbors[PORTAL]
            self.target = self.getNewTarget(direction)
            if self.target is not self.node:
                self.direction = direction
            else:
                self.target = self.getNewTarget(self.direction)

            if self.target is self.node:
                self.direction = STOP
            self.x = self.node.x
            self.y = self.node.y
        else:
            if self.oppositeDirection(direction):
                self.reverseDirection()

    def validDirection(self, direction):
        if direction is not STOP:
            if self.name in self.node.access[direction]:
                if self.node.neighbors[direction] is not None:
                    return True
        return False

    def getNewTarget(self, direction):
        if self.validDirection(direction):
            return self.node.neighbors[direction]
        return self.node

    def draw(self, screen):
        if self.image is not None:
            screen.blit(self.image, (self.x-8, self.y-8))
        else:
            pygame.draw.circle(self.screen, self.pacman.color,
                               (self.pacman.x, self.pacman.y), self.pacman.radius)


class Pellet(object):
    def __init__(self, row, column):
        self.name = PELLET
        self.x = column*DIM
        self.y = row*DIM
        self.color = (255, 255, 255)
        self.radius = 2
        self.collideRadius = 2
        self.points = 10
        self.visible = True

    def draw(self, screen):
        if self.visible:
            pygame.draw.circle(screen, self.color,
                               (self.x+8, self.y+8), self.radius)


class PowerPellet(Pellet):
    def __init__(self, row, column):
        Pellet.__init__(self, row, column)
        self.name = POWERPELLET
        self.radius = 8
        self.points = 50
        self.flashTime = 0.2
        self.timer = 0

    def update(self, dt):
        self.timer += dt
        if self.timer >= self.flashTime:
            self.visible = not self.visible
            self.timer = 0


class PelletGroup(object):
    def __init__(self, pelletfile):
        self.pelletList = []
        self.powerpellets = []
        self.data = self.readMazeFile(pelletfile)
        self.createPelletList(pelletfile)
        self.numEaten = 0

    def readMazeFile(self, textfile):
        return np.loadtxt(textfile, dtype='<U1')

    def update(self, dt):
        for powerpellet in self.powerpellets:
            powerpellet.update(dt)

    def createPelletList(self, data):
        for i in range(len(self.data)):
            for j in range(len(self.data[0])):
                if self.data[i][j] in ['.', '+']:
                    self.pelletList.append(Pellet(i, j))
                elif self.data[i][j] in ['P', 'p']:
                    pp = PowerPellet(i, j)
                    self.pelletList.append(pp)
                    self.powerpellets.append(pp)

    def draw(self, screen):
        for pellet in self.pelletList:
            pellet.draw(screen)


class Mode(object):
    def __init__(self):
        self.timer = 0
        self.scatter()

    def update(self, dt):
        self.timer += dt
        if self.timer >= self.time:
            if self.mode is SCATTER:
                self.chase()
            elif self.mode is CHASE:
                self.scatter()

    def scatter(self):
        self.mode = SCATTER
        self.time = 7
        self.timer = 0

    def chase(self):
        self.mode = CHASE
        self.time = 20
        self.timer = 0


class ModeController(object):
    def __init__(self, entity):
        self.timer = 0
        self.time = None
        self.mainmode = Mode()
        self.current = self.mainmode.mode
        self.entity = entity

    def freight(self):
        if self.current in [SCATTER, CHASE]:
            self.timer = 0
            self.time = 15
            self.current = FREIGHT
        elif self.current is FREIGHT:
            self.timer = 0

    def update(self, dt):
        self.mainmode.update(dt)
        if self.current is FREIGHT:
            self.timer += dt
            if self.timer >= self.time:
                self.time = None
                self.entity.normalMode()
                self.current = self.mainmode.mode
        elif self.current in [SCATTER, CHASE]:
            self.current = self.mainmode.mode

        if self.current is SPAWN:
            if self.entity.node == self.entity.spawnNode:
                self.entity.normalMode()
                self.current = self.mainmode.mode

    def setSpawnMode(self):
        if self.current is FREIGHT:
            self.current = SPAWN


class Entity(object):
    def __init__(self, node):
        self.name = None
        self.directions_x = {UP: 0, DOWN: 0, LEFT: -1, RIGHT: 1, STOP: 0}
        self.directions_y = {UP: -1, DOWN: 1, LEFT: 0, RIGHT: 0, STOP: 0}
        self.direction = STOP
        self.setSpeed(0.8)
        self.radius = 10
        self.collideRadius = 5
        self.color = (255, 255, 255)
        self.target = node
        self.visible = True
        self.disablePortal = False
        self.goal_x = 0
        self.goal_y = 0
        self.image = None
        self.directionMethod = self.randomDirection
        self.setStartNode(node)

    def reset(self):
        self.setStartNode(self.startNode)
        self.direction = STOP
        self.speed = 0.8
        self.visible = True

    def setStartNode(self, node):
        self.node = node
        self.startNode = node
        self.target = node
        self.x = node.x
        self.y = node.y

    def validDirection(self, direction):
        if direction is not STOP:
            if self.name in self.node.access[direction]:
                if self.node.neighbors[direction] is not None:
                    return True
        return False

    def goalDirection(self, directions):
        distances = []
        for direction in directions:
            aux_x = self.node.x + \
                self.directions_x[direction]*DIM - self.goal_x
            aux_y = self.node.y + \
                self.directions_y[direction]*DIM - self.goal_y
            aux = aux_x**2+aux_y**2
            distances.append(aux)
        index = distances.index(min(distances))
        return directions[index]

    def getNewTarget(self, direction):
        if self.validDirection(direction):
            return self.node.neighbors[direction]
        return self.node

    def keep_in_range(self):
        if self.target is not None:
            aux1_x = self.target.x-self.node.x
            aux1_y = self.target.y-self.node.y
            aux2_x = self.x-self.node.x
            aux2_y = self.y-self.node.y
            dist1 = aux1_x**2+aux1_y**2
            dist2 = aux2_x**2+aux2_y**2
            return dist2 >= dist1
        return False

    def reverseDirection(self):
        self.direction *= -1
        aux = self.node
        self.node = self.target
        self.target = aux

    def oppositeDirection(self, direction):
        if direction is not STOP:
            if direction == self.direction * -1:
                return True
        return False

    def setSpeed(self, speed):
        self.speed = speed * TILEWIDTH / 16

    def validDirections(self):
        directions = []
        for key in [UP, DOWN, LEFT, RIGHT]:
            if self.validDirection(key):
                if key != self.direction * -1:
                    directions.append(key)
        if len(directions) == 0:
            directions.append(self.direction * -1)
        return directions

    def randomDirection(self, directions):
        return directions[randint(0, len(directions)-1)]

    def update(self):
        self.x += self.directions_x[self.direction]*self.speed
        self.y += self.directions_y[self.direction]*self.speed

        if self.keep_in_range():
            self.node = self.target
            directions = self.validDirections()
            direction = self.directionMethod(directions)
            if not self.disablePortal:
                if self.node.neighbors[PORTAL] is not None:
                    self.node = self.node.neighbors[PORTAL]
            self.target = self.getNewTarget(direction)
            if self.target is not self.node:
                self.direction = direction
            else:
                self.target = self.getNewTarget(self.direction)

            self.x = self.node.x
            self.y = self.node.y

    def reset(self):
        self.setStartNode(self.startNode)
        self.direction = STOP
        self.speed = 0.75
        self.visible = True

    def draw(self, screen):
        if self.visible:
            if self.image is not None:
                screen.blit(self.image, (self.x-8, self.y-8))
            else:
                pygame.draw.circle(screen, self.color,
                                   (self.x, self.y), self.radius)


class Ghost(Entity):
    def __init__(self, node, pacman=None, blinky=None):
        Entity.__init__(self, node)
        self.points = 200
        self.goal_x = 0
        self.goal_y = 0
        self.directionMethod = self.goalDirection
        self.mode = ModeController(self)
        self.blinky = blinky
        self.pacman = pacman

    def reset(self):
        Entity.reset(self)
        self.points = 200
        self.directionMethod = self.goalDirection

    def setSpawnNode(self, node):
        self.spawnNode = node

    def spawn(self):
        self.goal_x = self.spawnNode.x
        self.goal_y = self.spawnNode.y

    def startSpawn(self):
        self.mode.setSpawnMode()
        if self.mode.current == SPAWN:
            self.setSpeed(4)
            self.directionMethod = self.goalDirection
            self.spawn()

    def update(self, dt):
        self.mode.update(dt)
        self.sprites.update(dt)
        if self.mode.current is SCATTER:
            self.scatter()
        elif self.mode.current is CHASE:
            self.chase()
        Entity.update(self)

    def startFreight(self):
        self.mode.freight()
        self.pacman.speed = 0.9
        if self.mode.current == FREIGHT:
            self.setSpeed(0.5)
            self.directionMethod = self.randomDirection

    def normalMode(self):
        self.setSpeed(0.75)
        self.pacman.speed = 0.8
        self.directionMethod = self.goalDirection

    def scatter(self):
        self.goal_x = 0
        self.goal_y = 0
        self.setSpeed(0.75)

    def chase(self):
        self.goal_x = self.pacman.x
        self.goal_y = self.pacman.y
        self.setSpeed(0.75)


class Blinky(Ghost):
    def __init__(self, node, pacman=None, blinky=None):
        Ghost.__init__(self, node, pacman, blinky)
        self.name = BLINKY
        self.color = (255, 0, 0)
        self.sprites = GhostSprites(self)


class Pinky(Ghost):
    def __init__(self, node, pacman=None, blinky=None):
        Ghost.__init__(self, node, pacman, blinky)
        self.name = PINKY
        self.color = (255, 100, 150)
        self.sprites = GhostSprites(self)

    def scatter(self):
        self.goal_x = COLS*DIM
        self.goal_y = 0

    def chase(self):
        self.goal_x = self.pacman.x + \
            self.pacman.directions_x[self.pacman.direction] * DIM * 2
        self.goal_x = self.pacman.y + \
            self.pacman.directions_y[self.pacman.direction] * DIM * 2


class Inky(Ghost):
    def __init__(self, node, pacman=None, blinky=None):
        Ghost.__init__(self, node, pacman, blinky)
        self.name = INKY
        self.color = (100, 255, 255)
        self.sprites = GhostSprites(self)

    def scatter(self):
        self.goal_x = COLS*DIM
        self.goal_y = ROWS*DIM

    def chase(self):
        aux1_x = self.pacman.x + \
            self.pacman.directions_x[self.pacman.direction] * DIM * 2
        aux1_y = self.pacman.y + \
            self.pacman.directions_y[self.pacman.direction] * DIM * 2
        aux2_x = (aux1_x-self.blinky.x)*2
        aux2_y = (aux1_y-self.blinky.y)*2
        self.goal_x = self.blinky.x+aux2_x
        self.goal_y = self.blinky.y+aux2_y


class Clyde(Ghost):
    def __init__(self, node, pacman=None, blinky=None):
        Ghost.__init__(self, node, pacman, blinky)
        self.name = CLYDE
        self.color = (230, 190, 40)
        self.sprites = GhostSprites(self)

    def scatter(self):
        self.goal_x = 0
        self.goal_y = DIM*ROWS

    def chase(self):
        d_x = self.pacman.x - self.x
        d_y = self.pacman.y - self.y
        ds = d_x**2+d_y**2
        if ds <= (DIM * 8)**2:
            self.scatter()
        else:
            self.goal_x = self.pacman.x
            self.goal_y = self.pacman.y


class GhostGroup(object):
    def __init__(self, node, pacman):
        self.blinky = Blinky(node, pacman)
        self.pinky = Pinky(node, pacman)
        self.inky = Inky(node, pacman, self.blinky)
        self.clyde = Clyde(node, pacman)
        self.ghosts = [self.blinky, self.pinky, self.inky, self.clyde]

    def __iter__(self):
        return iter(self.ghosts)

    def hideGhosts(self):
        for ghost in self:
            ghost.visible = False

    def showGhosts(self):
        for ghost in self:
            ghost.visible = True

    def update(self, dt):
        for ghost in self:
            ghost.update(dt)

    def startFreight(self):
        for ghost in self:
            ghost.startFreight()
        self.resetPoints()

    def setSpawnNode(self, node):
        for ghost in self:
            ghost.setSpawnNode(node)

    def updatePoints(self):
        for ghost in self:
            ghost.points *= 2

    def resetPoints(self):
        for ghost in self:
            ghost.points = 200

    def reset(self):
        for ghost in self:
            ghost.reset()

    def hide(self):
        for ghost in self:
            ghost.visible = False

    def show(self):
        for ghost in self:
            ghost.visible = True

    def draw(self, screen):
        for ghost in self:
            ghost.draw(screen)


class Pause(object):
    def __init__(self, paused=False):
        self.paused = paused

    def flip(self):
        self.paused = not self.paused


class Text(object):
    def __init__(self, text, color, x, y, size, time=None, id=None, visible=True):
        self.id = id
        self.text = text
        self.color = color
        self.size = size
        self.visible = visible
        self.position_x = x
        self.position_y = y
        self.timer = 0
        self.lifespan = time
        self.label = None
        self.destroy = False
        self.font = pygame.font.Font("PressStart2P-Regular.ttf", self.size)
        self.createLabel()

    def createLabel(self):
        self.label = self.font.render(self.text, 1, self.color)

    def setText(self, newtext):
        self.text = str(newtext)
        self.createLabel()

    def update(self, dt):
        if self.lifespan is not None:
            self.timer += dt
            if self.timer >= self.lifespan:
                self.timer = 0
                self.lifespan = None
                self.destroy = True

    def draw(self, screen):
        if self.visible:
            screen.blit(self.label, (self.position_x, self.position_y))


class TextGroup(object):
    def __init__(self):
        self.nextid = 10
        self.alltext = {}
        self.setupText()
        self.showText(READYTXT)

    def addText(self, text, color, x, y, size, time=None, id=None):
        self.nextid += 1
        self.alltext[self.nextid] = Text(
            text, color, x, y, size, time=time, id=id)
        return self.nextid

    def removeText(self, id):
        self.alltext.pop(id)

    def setupText(self):
        size = DIM
        self.alltext[SCORETXT] = Text(
            "0".zfill(8), (255, 255, 255), 0, DIM, size)
        self.alltext[LEVELTXT] = Text(str(1).zfill(
            3), (255, 255, 255), 25*DIM, DIM, size)
        self.alltext[READYTXT] = Text(
            "READY!", (255, 255, 0), 11.25*DIM, 20*DIM, size, visible=False)
        self.alltext[PAUSETXT] = Text(
            "PAUSED!", (255, 255, 0), 10.625*DIM, 20*DIM, size, visible=False)
        self.alltext[GAMEOVERTXT] = Text(
            "GAMEOVER!", (255, 255, 0), 10*DIM, 20*DIM, size, visible=False)
        self.alltext[WINNER] = Text(
            "WINNER!", (255, 255, 0), 10.625*DIM, 20*DIM, size, visible=False)
        self.addText("SCORE", (255, 255, 255), 0, 0, size)
        self.addText("LEVEL", (255, 255, 255), 23*DIM, 0, size)

    def update(self, dt):
        for tkey in list(self.alltext.keys()):
            self.alltext[tkey].update(dt)
            if self.alltext[tkey].destroy:
                self.removeText(tkey)

    def showText(self, id):
        self.hideText()
        self.alltext[id].visible = True

    def hideText(self):
        self.alltext[READYTXT].visible = False
        self.alltext[PAUSETXT].visible = False
        self.alltext[WINNER].visible = False
        self.alltext[GAMEOVERTXT].visible = False

    def updateScore(self, score):
        self.updateText(SCORETXT, str(score).zfill(8))

    def updateLevel(self, level):
        self.updateText(LEVELTXT, str(level + 1).zfill(3))

    def updateText(self, id, value):
        if id in self.alltext.keys():
            self.alltext[id].setText(value)

    def render(self, screen):
        for tkey in list(self.alltext.keys()):
            self.alltext[tkey].draw(screen)


class Spritesheet(object):
    def __init__(self):
        self.sheet = pygame.image.load("spritesheet.png").convert()
        transcolor = self.sheet.get_at((0, 0))
        self.sheet.set_colorkey(transcolor)
        width = int(self.sheet.get_width() / DIM * TILEWIDTH)
        height = int(self.sheet.get_height() / DIM * TILEHEIGHT)
        self.sheet = pygame.transform.scale(self.sheet, (width, height))

    def getImage(self, x, y, width, height):
        x *= TILEWIDTH
        y *= TILEHEIGHT
        self.sheet.set_clip(pygame.Rect(x, y, width, height))
        return self.sheet.subsurface(self.sheet.get_clip())


class PacmanSprites(Spritesheet):
    def __init__(self, entity):
        Spritesheet.__init__(self)
        self.entity = entity
        self.entity.image = self.getStartImage()
        self.animations = {}
        self.defineAnimations()
        self.stopimage = (8, 0)

    def defineAnimations(self):
        self.animations[LEFT] = Animator(((8, 0), (0, 0), (0, 2), (0, 0)))
        self.animations[RIGHT] = Animator(((10, 0), (2, 0), (2, 2), (2, 0)))
        self.animations[UP] = Animator(((10, 2), (6, 0), (6, 2), (6, 0)))
        self.animations[DOWN] = Animator(((8, 2), (4, 0), (4, 2), (4, 0)))

    def update(self, dt):
        if self.entity.alive == True:
            if self.entity.direction == LEFT:
                self.entity.image = self.getImage(
                    *self.animations[LEFT].update(dt))
                self.stopimage = (8, 0)
            elif self.entity.direction == RIGHT:
                self.entity.image = self.getImage(
                    *self.animations[RIGHT].update(dt))
                self.stopimage = (10, 0)
            elif self.entity.direction == DOWN:
                self.entity.image = self.getImage(
                    *self.animations[DOWN].update(dt))
                self.stopimage = (8, 2)
            elif self.entity.direction == UP:
                self.entity.image = self.getImage(
                    *self.animations[UP].update(dt))
                self.stopimage = (10, 2)
            elif self.entity.direction == STOP:
                self.entity.image = self.getImage(*self.stopimage)

    def reset(self):
        for key in list(self.animations.keys()):
            self.animations[key].reset()

    def getStartImage(self):
        return self.getImage(8, 0)

    def getImage(self, x, y):
        return Spritesheet.getImage(self, x, y, 2*TILEWIDTH, 2*TILEHEIGHT)


class GhostSprites(Spritesheet):
    def __init__(self, entity):
        Spritesheet.__init__(self)
        self.x = {BLINKY: 0, PINKY: 2, INKY: 4, CLYDE: 6}
        self.entity = entity
        self.entity.image = self.getStartImage()

    def getStartImage(self):
        return self.getImage(self.x[self.entity.name], 4)

    def getImage(self, x, y):
        return Spritesheet.getImage(self, x, y, 2*TILEWIDTH, 2*TILEHEIGHT)

    def update(self, dt):
        x = self.x[self.entity.name]
        if self.entity.direction == LEFT:
            self.entity.image = self.getImage(x, 8)
        elif self.entity.direction == RIGHT:
            self.entity.image = self.getImage(x, 10)
        elif self.entity.direction == DOWN:
            self.entity.image = self.getImage(x, 6)
        elif self.entity.direction == UP:
            self.entity.image = self.getImage(x, 4)
        if self.entity.mode.current == FREIGHT:
            self.entity.image = self.getImage(10, 4)
        if self.entity.speed == 4:
            if self.entity.direction == LEFT:
                self.entity.image = self.getImage(8, 8)
            elif self.entity.direction == RIGHT:
                self.entity.image = self.getImage(8, 10)
            elif self.entity.direction == DOWN:
                self.entity.image = self.getImage(8, 6)
            elif self.entity.direction == UP:
                self.entity.image = self.getImage(8, 4)


class LifeSprites(Spritesheet):
    def __init__(self, numlives):
        Spritesheet.__init__(self)
        self.resetLives(numlives)

    def removeImage(self):
        if len(self.images) > 0:
            self.images.pop(0)

    def resetLives(self, numlives):
        self.images = []
        for i in range(numlives):
            self.images.append(self.getImage(0, 0))

    def getImage(self, x, y):
        return Spritesheet.getImage(self, x, y, 2*TILEWIDTH, 2*TILEHEIGHT)


class MazeSprites(Spritesheet):
    def __init__(self, mazefile, rotfile):
        Spritesheet.__init__(self)
        self.data = self.readMazeFile(mazefile)
        self.rotate = self.readMazeFile(rotfile)

    def getImage(self, x, y):
        return Spritesheet.getImage(self, x, y, TILEWIDTH, TILEHEIGHT)

    def readMazeFile(self, mazefile):
        return np.loadtxt(mazefile, dtype='<U1')

    def constructBackground(self, background, y):
        for row in list(range(self.data.shape[0])):
            for col in list(range(self.data.shape[1])):
                if self.data[row][col].isdigit():
                    x = int(self.data[row][col]) + 12
                    sprite = self.getImage(x, y)
                    rotval = int(self.rotate[row][col])
                    sprite = pygame.transform.rotate(sprite, rotval*90)
                    background.blit(sprite, (col*TILEWIDTH, row*TILEHEIGHT))
                elif self.data[row][col] == '=':
                    sprite = self.getImage(10, 8)
                    background.blit(sprite, (col*TILEWIDTH, row*TILEHEIGHT))

        return background


class Animator(object):
    def __init__(self, frames=[], speed=10, loop=True):
        self.frames = frames
        self.current_frame = 0
        self.speed = speed
        self.loop = loop
        self.dt = 0
        self.finished = False

    def reset(self):
        self.current_frame = 0
        self.finished = False

    def update(self, dt):
        if not self.finished:
            self.nextFrame(dt)
        if self.current_frame == len(self.frames):
            if self.loop:
                self.current_frame = 0
            else:
                self.finished = True
                self.current_frame -= 1

        return self.frames[self.current_frame]

    def nextFrame(self, dt):
        self.dt += dt
        if self.dt >= (1.0 / self.speed):
            self.current_frame += 1
            self.dt = 0


class PlayGame(object):
    def __init__(self):
        pygame.display.set_caption('PACMAN')
        self.screen = pygame.display.set_mode((SCREENWIDTH, SCREENHEIGHT))
        self.background = None
        self.level = 0
        self.pause = Pause(True)
        self.lives = 5
        self.score = 0
        self.textgroup = TextGroup()
        self.lifesprites = LifeSprites(self.lives)
        self.opening = pygame.mixer.Sound("pacman_beginning.wav")
        self.pacmanDeath = pygame.mixer.Sound("pacman_death.wav")
        self.eatGhost = pygame.mixer.Sound("pacman_eatghost.wav")


    def startGame(self):
        if self.level == 0:
            self.opening.play()
            self.nodes = NodeGroup("maze1.txt")
            self.background = pygame.surface.Surface(
                (SCREENWIDTH, SCREENHEIGHT)).convert()
            self.mazesprites = MazeSprites("maze1.txt", "maze1_rotation.txt")
            self.background = self.mazesprites.constructBackground(
                self.background, self.level % 3)
            self.nodes.create_portal(0, 17, 27, 17)
            homekey = self.nodes.createHomeNodes(11.5, 14)
            self.nodes.connectHomeNodes(homekey, (192, 224), LEFT)
            self.nodes.connectHomeNodes(homekey, (240, 224), RIGHT)
            self.pacman = PACMAN(self.nodes.nodeList[(240, 416)])
            self.pellets = PelletGroup("maze1.txt")
            self.ghosts = GhostGroup(self.nodes.pacman_position(), self.pacman)
            self.ghosts.blinky.setStartNode(self.nodes.nodeList[(216, 224)])
            self.ghosts.pinky.setStartNode(self.nodes.nodeList[(216, 272)])
            self.ghosts.inky.setStartNode(self.nodes.nodeList[(184, 272)])
            self.ghosts.clyde.setStartNode(self.nodes.nodeList[(248, 272)])
            self.ghosts.setSpawnNode(self.nodes.nodeList[(216, 272)])
            self.nodes.denyHomeAccess(self.pacman)
            self.nodes.denyHomeAccessList(self.ghosts)
            self.nodes.denyAccessList(
                self.nodes.nodeList[(216, 272)], LEFT, self.ghosts)
            self.nodes.denyAccessList(
                self.nodes.nodeList[(216, 272)], RIGHT, self.ghosts)
            self.ghosts.inky.startNode.denyAccess(RIGHT, self.ghosts.inky)
            self.ghosts.clyde.startNode.denyAccess(LEFT, self.ghosts.clyde)

        if self.level == 1:
            self.opening.play()
            self.nodes = NodeGroup("maze2.txt")
            self.background = pygame.surface.Surface(
                (SCREENWIDTH, SCREENHEIGHT)).convert()
            self.mazesprites = MazeSprites("maze2.txt", "maze2_rotation.txt")
            self.background = self.mazesprites.constructBackground(
                self.background, self.level % 3)
            self.nodes.create_portal(0, 4, 27, 4)
            self.nodes.create_portal(0, 26, 27, 26)
            homekey = self.nodes.createHomeNodes(11.5, 14)
            self.nodes.connectHomeNodes(homekey, (144, 224), LEFT)
            self.nodes.connectHomeNodes(homekey, (288, 224), RIGHT)
            self.pacman = PACMAN(self.nodes.nodeList[(256, 416)])
            self.pellets = PelletGroup("maze2.txt")
            self.ghosts = GhostGroup(self.nodes.pacman_position(), self.pacman)
            self.ghosts.blinky.setStartNode(self.nodes.nodeList[(216, 224)])
            self.ghosts.pinky.setStartNode(self.nodes.nodeList[(216, 272)])
            self.ghosts.inky.setStartNode(self.nodes.nodeList[(184, 272)])
            self.ghosts.clyde.setStartNode(self.nodes.nodeList[(248, 272)])
            self.ghosts.setSpawnNode(self.nodes.nodeList[(216, 272)])
            self.nodes.denyHomeAccess(self.pacman)
            self.nodes.denyHomeAccessList(self.ghosts)
            self.nodes.denyAccessList(
                self.nodes.nodeList[(216, 272)], LEFT, self.ghosts)
            self.nodes.denyAccessList(
                self.nodes.nodeList[(216, 272)], RIGHT, self.ghosts)
            self.ghosts.inky.startNode.denyAccess(RIGHT, self.ghosts.inky)
            self.ghosts.clyde.startNode.denyAccess(LEFT, self.ghosts.clyde)

        if self.level == 2:
            self.opening.play()
            self.nodes = NodeGroup("maze3.txt")
            self.background = pygame.surface.Surface(
                (SCREENWIDTH, SCREENHEIGHT)).convert()
            self.mazesprites = MazeSprites("maze3.txt", "maze3_rotation.txt")
            self.background = self.mazesprites.constructBackground(
                self.background, self.level % 3)
            self.nodes.create_portal(0, 10, 27, 10)
            self.nodes.create_portal(0, 23, 27, 23)
            homekey = self.nodes.createHomeNodes(11.5, 14)
            self.nodes.connectHomeNodes(homekey, (144, 224), LEFT)
            self.nodes.connectHomeNodes(homekey, (288, 224), RIGHT)
            self.pacman = PACMAN(self.nodes.nodeList[(240, 416)])
            self.pellets = PelletGroup("maze3.txt")
            self.ghosts = GhostGroup(self.nodes.pacman_position(), self.pacman)
            self.ghosts.blinky.setStartNode(self.nodes.nodeList[(216, 224)])
            self.ghosts.pinky.setStartNode(self.nodes.nodeList[(216, 272)])
            self.ghosts.inky.setStartNode(self.nodes.nodeList[(184, 272)])
            self.ghosts.clyde.setStartNode(self.nodes.nodeList[(248, 272)])
            self.ghosts.setSpawnNode(self.nodes.nodeList[(216, 272)])
            self.nodes.denyHomeAccess(self.pacman)
            self.nodes.denyHomeAccessList(self.ghosts)
            self.nodes.denyAccessList(
                self.nodes.nodeList[(216, 272)], LEFT, self.ghosts)
            self.nodes.denyAccessList(
                self.nodes.nodeList[(216, 272)], RIGHT, self.ghosts)
            self.ghosts.inky.startNode.denyAccess(RIGHT, self.ghosts.inky)
            self.ghosts.clyde.startNode.denyAccess(LEFT, self.ghosts.clyde)

        if self.level == 3:
            self.textgroup.showText(WINNER)
            self.update()
            self.display_screen(self.screen)
            pygame.quit()

    def restartGame(self):
        self.lives = 5
        self.level = 0
        self.pause.paused = True
        self.score = 0
        self.textgroup.updateScore(self.score)
        self.textgroup.updateLevel(self.level)
        self.textgroup.showText(READYTXT)
        self.lifesprites.resetLives(self.lives)
        self.startGame()

    def resetLevel(self):
        self.pause.paused = True
        if self.level == 0:
            self.pacman.reset(self.nodes.nodeList[(240, 416)])
        if self.level == 1:
            self.pacman.reset(self.nodes.nodeList[(256, 416)])
        if self.level == 2:
            self.pacman.reset(self.nodes.nodeList[(240, 416)])
        self.ghosts.reset()

    def update(self):
        if self.pause.paused == False:
            self.ghosts.update(dt)
            self.pellets.update(dt)
            self.checkGhostEvents()
            self.checkPelletEvents()
        if self.pacman.alive:
            if not self.pause.paused:
                self.pacman.update()
        else:
            self.pacman.update()
        self.textgroup.update(dt)
        self.checkEvents()
        self.display_screen()

    def updateScore(self, points):
        self.score += points
        self.textgroup.updateScore(self.score)

    def checkEvents(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                exit()
            if event.type == KEYDOWN:
                if event.key == K_SPACE:
                    self.pause.flip()
                    if not self.pause.paused:
                        self.textgroup.hideText()
                        self.ghosts.showGhosts()
                    else:
                        self.textgroup.showText(PAUSETXT)
                        self.ghosts.hideGhosts()

    def display_screen(self):
        self.screen.fill((0, 0, 0))
        self.screen.blit(self.background, (0, 0))
        self.pacman.draw(self.screen)
        self.pellets.draw(self.screen)
        self.ghosts.draw(self.screen)
        self.textgroup.render(self.screen)
        for i in range(len(self.lifesprites.images)):
            x = self.lifesprites.images[i].get_width() * i
            y = SCREENHEIGHT - self.lifesprites.images[i].get_height()
            self.screen.blit(self.lifesprites.images[i], (x, y))
        pygame.display.update()

    def checkPelletEvents(self):
        pellet = self.pacman.eatPellets(self.pellets.pelletList)
        if pellet:
            self.pellets.numEaten += 1
            self.updateScore(pellet.points)
            self.pellets.pelletList.remove(pellet)
            if self.pellets.numEaten == 30:
                self.ghosts.inky.startNode.allowAccess(RIGHT, self.ghosts.inky)
            if self.pellets.numEaten == 70:
                self.ghosts.clyde.startNode.allowAccess(
                    LEFT, self.ghosts.clyde)
            if pellet.name == POWERPELLET:
                self.ghosts.startFreight()
            if len(self.pellets.pelletList) ==100:
                self.ghosts.hideGhosts()
                self.display_screen()
                pygame.time.wait(2000)
                self.textgroup.showText(READYTXT)
                self.nextLevel()

    def checkGhostEvents(self):
        for ghost in self.ghosts:
            if self.pacman.collideGhost(ghost):
                if ghost.mode.current is FREIGHT:
                    self.eatGhost.play()
                    self.updateScore(ghost.points)
                    self.textgroup.addText(
                        str(ghost.points), (255, 255, 255), ghost.x, ghost.y, 8, time=2)
                    self.ghosts.updatePoints()
                    ghost.startSpawn()
                    self.nodes.allowHomeAccess(ghost)
                elif ghost.mode.current is not SPAWN:
                    if self.pacman.alive:
                        self.pacmanDeath.play()
                        self.lives -= 1
                        self.lifesprites.removeImage()
                        self.pacman.die()
                        self.ghosts.hideGhosts()
                        for i in range(12):
                            self.pacman.image = self.pacman.sprites.getImage(
                                2*i, 12)
                            self.pacman.draw(self.screen)
                            self.display_screen()
                            pygame.time.wait(50)
                        if self.lives <= 0:
                            self.textgroup.showText(GAMEOVERTXT)
                            self.display_screen()
                            pygame.time.wait(2000)
                            pygame.quit()
                        else:
                            pygame.time.wait(2000)
                            self.resetLevel()

    def nextLevel(self):
        self.ghosts.showGhosts()
        self.level += 1
        self.pause.paused = True
        self.textgroup.updateLevel(self.level)
        self.startGame()


game = PlayGame()
game.startGame()
while True:
    clock.tick(FPS)
    game.update()
