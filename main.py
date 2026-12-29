import sys
import os
import csv
import math
import random
import ctypes
import pathlib
import tkinter
from tkinter import messagebox
from time import sleep
from abc import ABCMeta, abstractmethod
import pygame
from pygame.locals import *
import numpy as np


class LoadImage:
    image_list = {}

    def __init__(self):
        image_list = {'title': pygame.image.load("res/title.png").convert()}
        folder_list = ['player', 'enemy', 'bg', 'item', 'block']

        for folder in folder_list:
            file_list = pathlib.Path(f'res/{folder}/').glob('*.png')

            for file in file_list:
                name = os.path.splitext(file.name)[0]
                data = pygame.image.load(f"res/{folder}/{file.name}").convert()

                if name == 'goal_pole':
                    data.set_colorkey((104, 255, 102), RLEACCEL)
                else:
                    data.set_colorkey((153, 255, 255), RLEACCEL)

                image_list[name] = data

        LoadImage.image_list = image_list


pygame.mixer.init(channels=1, buffer=128)


class Sound:
    SE_list = {}

    @classmethod
    def __init__(cls):
        file_list = pathlib.Path(f'SE/').glob('*.wav')

        for file in file_list:
            name = os.path.splitext(file.name)[0]
            data = pygame.mixer.Sound(f"SE/{file.name}")

            cls.SE_list[name] = data

    @classmethod
    def play_BGM(cls, name):
        pygame.mixer.music.load(f'BGM/{name}.mp3')
        pygame.mixer.music.play(-1)

    @classmethod
    def stop_BGM(cls):
        pygame.mixer.music.stop()

    @classmethod
    def play_SE(cls, name):
        cls.SE_list[name].fadeout(300)
        cls.SE_list[name].play()

    @classmethod
    def stop_SE(cls, name=''):
        if name == '':
            [cls.SE_list[_name].stop() for _name in cls.SE_list]
        else:
            cls.SE_list[name].stop()


class Text:
    text_list = []

    class __DrawText:
        def __init__(self, screen, sprite, text, x, y, tweak_x, tweak_y, size):
            self.screen = screen
            self.sprite = sprite
            self.text = text
            self.x = x
            self.y = y
            self.tweak_x = tweak_x
            self.tweak_y = tweak_y
            self.size = size

            self.time = 120

        def draw(self):
            if self.sprite is not None:
                self.x = self.sprite.rect.right + self.tweak_x
                self.y = self.sprite.rect.top + self.tweak_y

                if self.x < -20:
                    return True

            font = pygame.font.Font("res/sazanami-gothic.ttf", 17)

            text_outline = font.render(self.text, True, (0, 0, 0))
            for tweak in range(2):
                for i in range(4):
                    rad = i / 2 * np.pi
                    x = np.cos(rad) + self.x
                    y = np.sin(rad) + self.y
                    self.screen.blit(text_outline, [x + tweak, y])

            text_main = font.render(self.text, True, (255, 255, 255))
            for tweak in range(2):
                self.screen.blit(text_main, [self.x + tweak, self.y])

            return False

    @classmethod
    def set(cls, screen, text, x=0, y=0, size=20, sprite=None, tweak_x=0, tweak_y=0):
        if type(text) is str:
            cls.text_list.append(cls.__DrawText(screen, sprite, text, x, y, tweak_x, tweak_y, size))

        elif type(text) is list:
            index = random.randint(0, len(text) - 1)
            cls.text_list.append(cls.__DrawText(screen, sprite, text[index], x, y, tweak_x, tweak_y, size))

    @classmethod
    def update(cls):
        isRemove = False
        for count, text in enumerate(cls.text_list):
            if count < 3:
                isRemove = text.draw()

            text.time -= 1
            if text.time == 0 or isRemove:
                cls.text_list.remove(text)


class SpriteObject(pygame.sprite.Sprite):
    def __init__(self, screen, img_name, data, x, y, tweak_x=0, tweak_y=0):
        pygame.sprite.Sprite.__init__(self)
        self.screen = screen
        self.specific = None
        self.data = data

        self.name = img_name
        self.image = LoadImage.image_list[img_name]

        def _load_image():
            img = [self.image]

            if "1" in self.name:
                for i in range(2, 5):
                    name = self.name[:-1] + str(i)
                    if name in LoadImage.image_list:
                        img.append(LoadImage.image_list[name])

            return img

        self.img_left = _load_image()
        self.img_right = [pygame.transform.flip(img, True, False) for img in self.img_left]

        self.x = int(x * 29 + tweak_x)
        self.y = int(y * 29 - 12 + tweak_y)

        self.x_speed = 0.5
        self.y_speed = 0.0
        self.direction = 1
        self.isPhysics = True

        self.isEvent = False
        self._event = False

        self.width = self.image.get_width()
        self.height = self.image.get_height()

        self.rect = Rect(self.x - SpritePlayer.initial_scroll_sum, self.y, self.width, self.height)
        screen.blit(self.image, self.rect)

        self.isGrounding = False

        self.START_RANGE_X = -100
        self.END_RANGE_X = 500
        self.START_RANGE_Y = -50
        self.END_RANGE_Y = 500
        self.isDraw = False
        self.isRemove = False

    def update(self, list_number=0):

        if self.x - SpritePlayer.scroll_sum < self.END_RANGE_X and not self.isEvent:
            self.isDraw = True

        if self.isDraw:
            if self.direction != 0:
                self.x -= self.x_speed * self.direction
            self.y_speed += SpritePlayer.FALL_ACCELERATION if self.isPhysics else 0

            self.rect.left = self.x - SpritePlayer.scroll_sum
            self.rect.top += self.y_speed

            if self.direction != -1 or list_number == -1:
                self.screen.blit(self.img_left[list_number], self.rect)
            else:
                self.screen.blit(self.img_right[list_number], self.rect)

        if self.x - SpritePlayer.scroll_sum < self.START_RANGE_X \
                or not self.START_RANGE_Y < self.rect.top < self.END_RANGE_Y:
            self.isRemove = True

    def collision(self, block_list):
        def _collision_x():
            start_x = self.rect.left + self.x_speed - 2
            start_y = self.rect.top + 15
            end_x = (self.width + 4) / 2
            end_y = self.height - 20

            new_rect_left = Rect(start_x, start_y, end_x, end_y)

            start_x += end_x
            new_rect_right = Rect(start_x, start_y, end_x, end_y)

            for block in block_list:
                collide_left = new_rect_left.colliderect(block.rect)
                collide_right = new_rect_right.colliderect(block.rect)

                if block.name not in SpriteBlock.BG:
                    if collide_left:
                        self.direction = -1
                    elif collide_right:
                        self.direction = 1

        def _collision_y():
            start_x = self.rect.left + self.x_speed + 2
            start_y = self.rect.top + self.y_speed + SpritePlayer.FALL_ACCELERATION * 2
            end_x = self.width - 4
            end_y = (self.height - 2) / 2

            new_rect_top = Rect(start_x, start_y, end_x, end_y)

            start_y += end_y
            new_rect_bottom = Rect(start_x, start_y, end_x, end_y)

            for block in block_list:
                collide_top = new_rect_top.colliderect(block.rect)
                collide_bottom = new_rect_bottom.colliderect(block.rect)

                if block.name not in SpriteBlock.BG:
                    if collide_top:
                        self.rect.top = block.rect.bottom
                        self.y_speed /= -3
                        return False

                    elif collide_bottom:
                        self.rect.top = block.rect.top - self.height + 3
                        self.y_speed = 0.0
                        return True

            return False

        self.isGrounding = _collision_y()
        return _collision_x()

    def sprite_collision(self, sprite):
        def _sprite_collision_x(_side_function):
            if sprite.name == 'player':
                start_x = sprite.rect.left + sprite.x_speed + 2
                start_y = sprite.y + SpritePlayer.FALL_ACCELERATION * 2 + 10
                end_x = sprite.width - 4
                end_y = sprite.height - 30
            else:
                start_x = sprite.rect.left + sprite.x_speed
                start_y = sprite.rect.top
                end_x = sprite.width
                end_y = sprite.height

            new_rect = Rect(start_x, start_y, end_x, end_y)

            collide = new_rect.colliderect(self.rect)

            if collide:
                _side_function()
                return True
            return False

        def _sprite_collision_y(_top_function, _bottom_function):
            start_x = sprite.rect.left + 4
            start_y = sprite.y + sprite.y_speed + SpritePlayer.FALL_ACCELERATION * 2 + 4
            end_x = sprite.width - 8
            end_y = (sprite.height / 3) - 2

            new_rect_top = Rect(start_x, start_y, end_x, end_y)

            start_x = sprite.rect.left + 4
            end_x = sprite.width - 8
            start_y += end_y + 3
            end_y += 6
            new_rect_bottom = Rect(start_x, start_y, end_x, end_y)

            collide_top = new_rect_top.colliderect(self.rect)
            collide_bottom = new_rect_bottom.colliderect(self.rect)

            if collide_top:
                _top_function()
                return True

            if collide_bottom and not sprite.isGrounding:
                _bottom_function()
                return True

            return False

        return _sprite_collision_x, _sprite_collision_y


class SpriteBlock(pygame.sprite.Sprite):
    BG = ['bg', 'mountain', 'grass', 'cloud1', 'cloud2', 'cloud3',
          'cloud4', 'end', 'halfway', 'round', 'triangle', 'goal_pole', 'beam', 'beam', 'block34', 'magma', 'cloud5']

    def __init__(self, screen, img_name, data, x, y, tweak_x=0, tweak_y=0, group='', hide=False):
        pygame.sprite.Sprite.__init__(self)
        self.screen = screen

        self.data = data
        self.isHide = hide
        self.isAnimation = False
        self.group = group

        self.name = img_name
        self.image = LoadImage.image_list[img_name]

        self.x = int(x * 29 + tweak_x)
        self.y = int(y * 29 - 12 + tweak_y)

        self.width = self.image.get_width()
        self.height = self.image.get_height()

        self.rect = Rect(self.x - SpritePlayer.initial_scroll_sum, self.y, self.width, self.height)
        screen.blit(self.image, self.rect)

        self.START_RANGE = -150
        self.END_RANGE = 480

        self.isThorns = False
        self.thorns_img = LoadImage.image_list['block38']
        self.thorns_tweak_x = self.width / 2 - self.thorns_img.get_width() / 2 - 1
        self.thorns_tweak_y = self.height / 2 - self.thorns_img.get_height() / 2 - 1

    def update(self):
        self.rect.left = self.x - SpritePlayer.scroll_sum

        if self.START_RANGE < self.x - SpritePlayer.scroll_sum < self.END_RANGE:
            if self.isThorns:
                thorns_x = self.rect.left + self.thorns_tweak_x
                thorns_y = self.rect.top + self.thorns_tweak_y
                self.screen.blit(self.thorns_img, (thorns_x, thorns_y))

            is_bg = self.name in SpriteBlock.BG
            if self.data == 9.2:
                is_bg = False

            if not self.isHide and not is_bg:
                image_update_targets = []

            if not self.isHide:
                self.screen.blit(self.image, self.rect)


class SpritePlayer(pygame.sprite.Sprite):
    initial_x = initial_y = initial_scroll_sum = 0

    scroll = 0
    scroll_sum = 0

    FALL_ACCELERATION = 0.25

    def __init__(self, screen):
        pygame.sprite.Sprite.__init__(self)
        self.screen = screen
        self.name = 'player'

        img = LoadImage.image_list
        self.image = img['player1']
        self.img_right = [img['player1'], img['player2'], img['player3'], img['player4'], img['player5']]
        self.img_left = [pygame.transform.flip(img, True, False) for img in self.img_right]

        self.x_speed = self.y_speed = 0.0
        self.max_speed = 0
        self.JUMP_SPEED = 0

        self.AIR_MAX_SPEED = 3

        self.isGrounding = True
        self.isJump = False
        self.isDeath = False

        self.goal = None
        self.dive_dokan = None

        self.x = SpritePlayer.initial_x
        self.y = SpritePlayer.initial_y
        SpritePlayer.scroll_sum = SpritePlayer.initial_scroll_sum
        self.width = self.image.get_width()
        self.height = self.image.get_height()
        self.rect = Rect(self.x, self.y, self.width, self.height)

    def update(self, image):
        self.rect.left = self.x
        self.rect.top = self.y
        self.screen.blit(image, self.rect)

    def limit_air_speed(self):
        if abs(self.x_speed) < self.AIR_MAX_SPEED:
            self.max_speed = self.AIR_MAX_SPEED
        else:
            self.max_speed = abs(self.x_speed)


class Stage:
    player_object = None
    block_object_list = []
    enemy_object_list = []

    def __init__(self, screen, block_color, stage_name):
        self.screen = screen

        if hasattr(Stage, 'enemy_object_list') and Stage.enemy_object_list:
            for enemy in list(Stage.enemy_object_list):
                if hasattr(enemy, 'kill'):
                    enemy.kill()

        Stage.player_object = SpritePlayer(screen)
        self.sheet_name = stage_name

        Stage.block_object_list.clear()
        Stage.enemy_object_list.clear()

        self._mode = 7 * (block_color - 1)

        if stage_name in ('stage10', '1-10'):
            self.generate_random_stage()
        else:
            csv_path = f'res/stage/{stage_name}.csv'
            try:
                with open(csv_path, 'r', encoding='utf-8-sig') as f:
                    reader = csv.reader(f)
                    rows = [[cell.strip() for cell in row] for row in reader if any(cell.strip() for cell in row)]
            except FileNotFoundError:
                root = tkinter.Tk()
                root.withdraw()
                messagebox.showerror("エラー", f"{csv_path} が見つかりませんでした")
                pygame.quit()
                sys.exit()

            if not rows:
                self.stage_data = []
                self.draw()
                return

            max_cols = max(len(r) for r in rows)
            self.stage_data = []
            for x in range(max_cols):
                col_data = []
                for y in range(len(rows)):
                    val = rows[y][x] if x < len(rows[y]) else ''
                    if val != '':
                        try:
                            col_data.append(float(val))
                        except ValueError:
                            col_data.append(0.0)
                    else:
                        col_data.append(0.0)
                self.stage_data.append(col_data)

            self.draw()

    def update(self):
        for image in list(self.block_object_list):
            if image.rect.left < image.START_RANGE:
                image.remove()
                if image in self.block_object_list:
                    self.block_object_list.remove(image)

        for image in self.block_object_list:
            if image.name not in SpriteBlock.BG:
                image.update()
            if image.name == 'magma':
                if Stage.player_object.rect.colliderect(image.rect):
                    if not Stage.player_object.isDeath:
                        Stage.player_object.isDeath = True

    def draw(self):
        for x, list_data in enumerate(self.stage_data):
            for y, data in enumerate(list_data):
                try:
                    stage_position_up = self.stage_data[x][y - 1]
                    stage_position_down = self.stage_data[x][y + 1]
                    stage_position_left = self.stage_data[x - 1][y]
                    stage_position_right = self.stage_data[x + 1][y]
                except IndexError:
                    stage_position_up = stage_position_down = stage_position_left = stage_position_right = 0

                if data == 1 or data == 1.1 or data == 1.6 or (1.4 <= data <= 2.6 and data != 2.1):
                    self.block_add('block1', data, x, y, start=1, end=1.2, color=True)
                    self.block_add('block1', data, x, y, start=1.4, end=2.6, color=True)

                if data == 2.1:
                    self.block_add('block1', data, x, y, color=True)

                if data == 1.3:
                    group = 'end' if stage_position_right != 1.3 else ''
                    self.block_add('block1', data, x, y, group=group, color=True)

                self.block_add('block2', data, x, y, start=3, end=4.1, color=True)
                self.block_add('block3', data, x, y, start=5, end=6.1, color=True, hide=True)

                if data == 7:
                    self.block_add('block4', data, x, y, start=7, end=7.1, color=True)

                if data == 8:
                    if stage_position_up != 8:
                        self.block_add('block5', data, x, y, color=True)
                    else:
                        self.block_add('block6', data, x, y, color=True)

                if data == 45:
                    if 'sword' not in LoadImage.image_list:
                        try:
                            img_path = os.path.join("res", "block", "block34.png")
                            loaded_img = pygame.image.load(img_path).convert_alpha()
                            block_w = SpriteBlock(self.screen, 'block1', data, 0, 0).width
                            LoadImage.image_list['sword'] = pygame.transform.smoothscale(loaded_img, (block_w, block_w))
                        except Exception:
                            if 'block1' in LoadImage.image_list:
                                LoadImage.image_list['sword'] = LoadImage.image_list['block1']
                    self.block_add('sword', data, x, y, color=False)

                if data == 8.1:
                    if stage_position_up != 8.1:
                        group = 'start' if stage_position_left != 8.1 else ''
                    else:
                        group = 'end' if stage_position_right != 8.1 else ''
                    if stage_position_up != 8.1:
                        self.block_add('block5', data, x, y, group=group, color=True)
                    else:
                        self.block_add('block6', data, x, y, group=group, color=True)

                self.block_add('block7', data, x, y, 40, color=True)
                self.block_add('goal_pole', data, x, y, 9.1, tweak_x=3, tweak_y=-10)

                if data == 9.2:
                    self.block_add('fake_pole', data, x, y, tweak_x=3, tweak_y=-10, color=False)

                self.block_add('beam', data, x, y, 9.3, tweak_x=-88, tweak_y=4, hide=True)

                if data == 19:
                    self.block_add('cloud5', data, x, y, color=False)

                if data == 19.4:
                    self.block_add('cloud_solid', data, x, y, color=False)

                self.block_add('cloud2', data, x, y, start=19.1, end=19.2)
                self.block_add('cloud4', data, x, y, 19.3, hide=True)

                self.block_add('cloud2', data, x, y, start=19.1, end=19.2)
                self.block_add('cloud4', data, x, y, 19.3, hide=True)

                self.block_add('cloud2', data, x, y, start=19.1, end=19.2)
                self.block_add('cloud4', data, x, y, 19.3, hide=True)
                self.block_add('dokan1', data, x, y, 20)
                self.block_add('dokan1', data, x, y, start=20.2, end=20.5)

                if data == 20.1:
                    if stage_position_up == 20.2:
                        self.stage_data[x][y] = 20.2
                        self.block_add('dokan2', 20.2, x, y, tweak_x=0, tweak_y=1)
                    else:
                        self.block_add('dokan2', 20.1, x, y, tweak_x=0, tweak_y=1)

                self.block_add('grass', data, x, y, 22)
                self.block_add('mountain', data, x, y, 22.1)

                if data == 41:
                    if 'magma' not in LoadImage.image_list:
                        try:
                            img_path = os.path.join("res", "image_uuwuNX.png")
                            loaded_img = pygame.image.load(img_path).convert_alpha()
                            block_w = SpriteBlock(self.screen, 'block1', data, 0, 0).width
                            LoadImage.image_list['magma'] = pygame.transform.smoothscale(loaded_img, (block_w, block_w))
                        except Exception:
                            pass
                    self.block_add('magma', data, x, y, color=False)

                if data == 46:
                    if 'end_block' not in LoadImage.image_list:
                        try:
                            img_path = os.path.join("res", "block", "buhi.png")
                            loaded_img = pygame.image.load(img_path).convert_alpha()

                            block_w = SpriteBlock(self.screen, 'block1', data, 0, 0).width
                            LoadImage.image_list['end_block'] = pygame.transform.smoothscale(loaded_img, (block_w, block_w))
                        except Exception as e:
                            print(f"エンドブロック画像の読み込みエラー: {e}")
                            if 'block1' in LoadImage.image_list:
                                LoadImage.image_list['end_block'] = LoadImage.image_list['block1']

                    self.block_add('end_block', data, x, y, color=False)

                self.block_add('halfway', data, x, y, 24)

                self.block_add('end', data, x, y, 24.1)

                self.enemy_add('enemy', data, x, y, start=27, end=27.2)

                if data == 32:
                    self.enemy_add('missile', data, x, y)

                self.enemy_add('koura1', data, x, y, start=28, end=28.1, tweak_x=0, tweak_y=-12)

                self.enemy_add('fish1', data, x, y, 29, tweak_x=10)
                self.enemy_add('fish2', data, x, y, start=29.1, end=29.2, tweak_x=-10)

                self.block_add('bg', data, x, y, start=39, end=39.2, hide=True)

    def block_add(self, img_name, data, img_x, img_y, match=0.0,
                  start=0.0, end=0.0, tweak_x=0, tweak_y=0, group='', color=False, hide=False):
        name = f'block{int(img_name[-1:]) + self._mode}' if color else img_name

        sprite = SpriteBlock(self.screen, name, data, img_x, img_y, tweak_x, tweak_y, group, hide)
        sprite.sheet_name = self.sheet_name

        append = (lambda: self.block_object_list.append(sprite))

        self._add(append, data, match, start, end)

    def enemy_add(self, name, data, img_x, img_y, match=0.0, start=0.0, end=0.0, tweak_x=0, tweak_y=0):
        append = (lambda: self.enemy_object_list.append(
            SpriteObject(self.screen, name, data, img_x, img_y, tweak_x, tweak_y)
        ))

        self._add(append, data, match, start, end)

    def _add(self, append, data, match, start, end):
        if match != 0.0:
            if data == match:
                append()

        elif start != 0.0 or end != 0.0:
            start = int(start * 10)
            end = int(end * 10)
            for i in range(start, end + 1):
                if data == i / 10:
                    append()

        else:
            append()


class AbstractBlock(metaclass=ABCMeta):
    def __init__(self):
        self.isSuccess = False
        self.isGenerate = False

    @abstractmethod
    def update(self):
        pass


class Coin(AbstractBlock):
    generate_count = 0

    def __init__(self, screen, block, isLot=False):
        Sound.play_SE('coin')
        super().__init__()
        self.screen = screen
        self.block = block

        self.isLot = isLot
        self.GENERATE_MAX = 20

        block.name = 'block3'
        block.data = 5
        block.image = LoadImage.image_list[block.name]

        self.image = LoadImage.image_list['item1']

        self.image = LoadImage.image_list['item1']

        self.x = self.block.x - SpritePlayer.scroll_sum
        self.y = block.rect.top - 8
        self.start_y = self.y
        self.y_speed = 4.0

    def update(self):
        if self.isLot and self.start_y - self.y > 20:
            self.isLot = False
            self.isGenerate = True

        if self.start_y - self.y > 70:
            self.isSuccess = True

        self.x = self.block.x - SpritePlayer.scroll_sum
        self.y -= self.y_speed
        self.y_speed -= 0.1
        self.screen.blit(self.image, (self.x, round(self.y)))


class Break(AbstractBlock):
    def __init__(self, screen, block):
        Sound.play_SE('brockbreak')
        super().__init__()
        self.screen = screen

        self.SPECIFIC_FALL_ACCELERATION = 0.5

        self.x = block.rect.left + int(block.width / 2)
        self.y_top = block.rect.top
        self.y_bottom = block.rect.top + 5

        self.x_top_speed = self.x_bottom_speed = 0.0
        self.y_top_speed = 8.0
        self.y_bottom_speed = self.y_top_speed - 1.0

    def update(self):
        self.x -= SpritePlayer.scroll
        self.x_top_speed += 1.2
        self.x_bottom_speed += 1.4

        self.y_top_speed -= self.SPECIFIC_FALL_ACCELERATION
        self.y_top -= self.y_top_speed
        self.y_bottom_speed -= self.SPECIFIC_FALL_ACCELERATION
        self.y_bottom -= self.y_bottom_speed

        self.draw_circle(self.x + 4 + self.x_bottom_speed, self.y_bottom)
        self.draw_circle(self.x - 4 - self.x_bottom_speed, self.y_bottom)
        self.draw_circle(self.x + 3 + self.x_top_speed, self.y_top)
        self.draw_circle(self.x - 3 - self.x_top_speed, self.y_top)

        if self.y_top > 500:
            self.isSuccess = True

    def draw_circle(self, x, y):
        pygame.draw.circle(self.screen, (0, 0, 0), (int(x), int(y)), 10)
        pygame.draw.circle(self.screen, (135, 95, 45), (int(x), int(y)), 9)


class RideFall(AbstractBlock):
    def __init__(self):
        super().__init__()
        self.player = Stage.player_object
        self.y = self.y_speed = 0
        self.block_list = []

        start_x = end_x = 0

        for block in [b for b in Stage.block_object_list if b.data == 8.1]:
            if block.group == 'start':
                start_x = block.rect.left - block.width
            if block.group == 'end':
                end_x = block.rect.left + 3

            if start_x != 0:
                self.block_list.append(block)

            if end_x != 0:
                if start_x < self.player.rect.left < end_x:
                    break
                else:
                    start_x = end_x = 0
                    self.block_list = []

    def update(self):
        self.y_speed += SpritePlayer.FALL_ACCELERATION

        for block in self.block_list:
            block.isAnimation = True
            block.y += self.y_speed
            block.rect.top = block.y + 1

            if block.rect.top > 600:
                self.isSuccess = True
                block.isAnimation = False


class NearFall(AbstractBlock):
    def __init__(self, block_data):
        super().__init__()
        self.player = Stage.player_object
        self.block = block_data
        self.block_list = []
        self.y_speed = 0
        self.previous_y = 0

        for block in [b for b in Stage.block_object_list if b.data == 1.3]:
            self.block_list.append(block)
            if block.group == 'end':
                if block_data in self.block_list:
                    break
                else:
                    self.block_list = []

    def update(self):
        if self.player.isDeath:
            for block in self.block_list:
                block.rect.top = block.y + 20
        else:
            self.y_speed += SpritePlayer.FALL_ACCELERATION

            for block in self.block_list:
                block.isAnimation = True
                block.y += self.y_speed
                block.rect.top = block.y

                if block.rect.top > 600:
                    self.isSuccess = True
                    block.isAnimation = False


class Beam(AbstractBlock):
    instance = False

    def __init__(self, block):
        super().__init__()
        Beam.instance = True
        self.block = block

    def update(self):
        self.block.x -= 8

        if self.block.rect.left < -150:
            self.isSuccess = True


class EventEnemy(AbstractBlock):
    def __init__(self, block):
        super().__init__()
        self.block = block
        block.isAnimation = True

        _event_enemy_number = [27.2]
        self.enemy_list = []

        for enemy in Stage.enemy_object_list:
            if enemy.data in _event_enemy_number:
                if block.x - 210 < enemy.x < block.x + 210:
                    self.enemy_list.append(enemy)

        for enemy in self.enemy_list:
            enemy.rect.bottom = 0
            enemy.x -= 1
            enemy.y_speed += 0.5
            enemy.direction = 0

    def update(self):
        for enemy in self.enemy_list:
            enemy.isDraw = True

            if enemy.isGrounding:
                enemy.direction = 1
                enemy.isEvent = False


class AbstractSpriteAppear(metaclass=ABCMeta):
    def __init__(self, screen, block, img_name, data=0):
        Sound.play_SE('brockkinoko')
        self.screen = screen
        self.block = block
        self.player = Stage.player_object

        block.name = 'block3'
        block.data = 5
        block.image = LoadImage.image_list[block.name]

        self.isSuccess = False
        self.isAppear = False
        self.isGenerate = False

        self.sprite = SpriteObject(screen, img_name, data, -30, -30)

        self.sprite.direction = -1
        self.list_number = -1

        self.sprite.x = block.rect.left + int(block.width / 2 - self.sprite.width / 2) + SpritePlayer.scroll_sum
        self.sprite.rect.top = block.rect.top + 2
        self.start_y = self.sprite.rect.top

        self.START_RANGE_X = -50

    def update(self):
        if self.isAppear:
            self.move_animation()
        else:
            self.appear_animation()

        if self.sprite.x - SpritePlayer.scroll_sum < self.START_RANGE_X \
                or not self.sprite.START_RANGE_Y < self.sprite.rect.top < self.sprite.END_RANGE_Y:
            self.sprite.remove()
            self.isSuccess = True

    def appear_animation(self):
        if self.start_y - self.sprite.rect.top >= 29:
            self.isAppear = True

        self.sprite.rect.left = self.sprite.x - SpritePlayer.scroll_sum
        self.sprite.rect.top -= 1

        if self.list_number == -1:
            self.screen.blit(self.sprite.img_left[self.list_number], self.sprite.rect)
        else:
            self.screen.blit(self.sprite.img_right[self.list_number], self.sprite.rect)

    @abstractmethod
    def move_animation(self):
        self.sprite.update(self.list_number)

        self.sprite.collision(Stage.block_object_list)

        collision_x, collision_y = self.sprite.sprite_collision(self.player)
        collision_y(self.collision, self.collision)

    @abstractmethod
    def collision(self):
        self.isSuccess = True


class Kinoko(AbstractSpriteAppear):
    def __init__(self, screen, block):
        super().__init__(screen, block, 'item2')

    def move_animation(self):
        super().move_animation()

    def collision(self):
        super().collision()
        Sound.play_SE('powerup')
        Text.set(self.screen, 'まずい…', sprite=self.player)


class PoisonKinoko(AbstractSpriteAppear):
    generate_count = 0

    def __init__(self, screen, block, isLot=False):
        super().__init__(screen, block, 'item4')
        self.isLot = isLot
        self.GENERATE_MAX = -1
        self.sprite.x_speed = 1.0 if isLot else 0.5

    def move_animation(self):
        super().move_animation()

    def appear_animation(self):
        super().appear_animation()
        if self.isAppear:
            self.isGenerate = self.isLot

    def collision(self):
        super().collision()
        self.player.isDeath = True
        Text.set(self.screen, 'うほっ!!!!', sprite=self.player)


class Star(AbstractSpriteAppear):
    def __init__(self, screen, block):
        super().__init__(screen, block, 'item5')
        self.sprite.x_speed = 0.83

    def move_animation(self):
        self.sprite.update(self.list_number)

        self.sprite.collision(Stage.block_object_list)

        if self.sprite.isGrounding:
            self.sprite.y_speed = -7

        collision_x, collision_y = self.sprite.sprite_collision(self.player)
        collision_y(self.collision, self.collision)

    def collision(self):
        super().collision()
        self.player.isDeath = True
        Text.set(self.screen, 'ぐふぅ!!', sprite=self.player)


class EnemySprite(AbstractSpriteAppear):
    def __init__(self, screen, block, name):
        super().__init__(screen, block, name)

        self.sprite.direction = -1
        self.list_number = 0
        self.sprite.x -= 2

    def move_animation(self):
        self.sprite.specific = Round(self.screen, self.player, self.sprite)
        Stage.enemy_object_list.append(self.sprite)

        self.isSuccess = True
        self.sprite.remove()

    def collision(self):
        pass


class FlyDokan:
    def __init__(self, player):
        self.player = player
        self.player_y = float(self.player.y)

        self.x_speed = self.y_speed = 0.0
        self.direction = 1
        self.count = -40

        self.isFly = False

        for dokan in Stage.block_object_list:
            if dokan.data == 20.2:
                dokan.x -= 1
                self.player.x = dokan.x

    def update(self):
        self.count += 1

        if self.player_y < -900:
            self.player.isDeath = True

            self.y_speed = 0.0

        if self.x_speed > 5:
            self.isFly = True
            self.count = -30
            self.x_speed = 0

        if self.count >= 0:
            if self.isFly:
                self.y_speed += 0.2

            elif self.count == 0:
                self.x_speed = 1.0
                for dokan in Stage.block_object_list:
                    if dokan.data == 20.2:
                        dokan.x += 1

            elif self.count % 2 == 0:
                self.direction *= -1
                self.x_speed += 0.1

        self.player_y -= self.y_speed
        self.player.y = self.player_y

        for dokan in Stage.block_object_list:
            if dokan.data == 20.2:
                dokan.x += self.x_speed * self.direction
                dokan.y -= self.y_speed
                dokan.rect.top = int(dokan.y)
        return


class Enemy:
    def __init__(self, screen):
        self.screen = screen
        self.player = Stage.player_object

        self.specific_settings()

    def update(self):
        for enemy in Stage.enemy_object_list:
            enemy.update(enemy.specific.list_number)

            if enemy.isDraw:
                if enemy.isPhysics:
                    enemy.collision(Stage.block_object_list)

                player_collision_x, player_collision_y = enemy.sprite_collision(self.player)

                if not self.player.isDeath:
                    if not player_collision_x(enemy.specific.side_collision):
                        player_collision_y(enemy.specific.top_collision, enemy.specific.bottom_collision)

                enemy.specific.update()

            if enemy.isRemove:
                enemy.remove()
                Stage.enemy_object_list.remove(enemy)

    def specific_settings(self):
        for enemy in Stage.enemy_object_list:
            if enemy.name == "enemy":
                enemy.specific = Round(self.screen, self.player, enemy)

            elif enemy.name == 'koura1':
                enemy.specific = Koura(self.screen, self.player, enemy)

            elif enemy.name == 'fish1' or enemy.name == 'fish2':
                enemy.specific = Fish(self.screen, self.player, enemy)

            elif enemy.name == 'enemy_missile' or enemy.data == 32:
                enemy.specific = MissileEnemy(self.screen, self.player, enemy)

            elif enemy.name == 'boon1' or enemy.data == 33:
                enemy.specific = BoonEnemy(self.screen, self.player, enemy)

            else:
                enemy.specific = Round(self.screen, self.player, enemy)


class AbstractEnemy(metaclass=ABCMeta):
    def __init__(self, screen, player, enemy, kill_text):
        self.screen = screen
        self.player = player
        self.enemy = enemy

        self.kill_text = kill_text
        self.list_number = 0

    @abstractmethod
    def update(self): pass

    @abstractmethod
    def top_collision(self): pass

    @abstractmethod
    def bottom_collision(self): pass

    @abstractmethod
    def side_collision(self): pass

    def kill(self):
        self.player.isDeath = True
        Text.set(self.screen, self.kill_text, sprite=self.enemy)


class Round(AbstractEnemy):
    def __init__(self, screen, player, enemy):
        kill_text = [
            "遅すぎるんだよ!!",
            "無駄無駄無駄無駄ァ!!",
            "テラヨワス",
            "ぷー クスクス",
            "強靭!!無敵!!最強!!!!",
            "性能の差だな…",
            "カエレ!!",
            "ニマニマ"
        ]
        super().__init__(screen, player, enemy, kill_text)

        enemy.isEvent = True if enemy.data == 27.2 else False

    def update(self): pass

    def top_collision(self): super().kill()

    def bottom_collision(self):
        if self.enemy.data == 27.1:
            Sound.play_SE('humi')
            self.player.y_speed = self.player.JUMP_SPEED - 4.7
            self.player.y -= 10
            self.player.limit_air_speed()
        else:
            Sound.play_SE('humi')
            if self.enemy in Stage.enemy_object_list:
                self.enemy.remove()
                Stage.enemy_object_list.remove(self.enemy)
            self.player.isGrounding = True
            self.player.isJump = True
            self.player.y_speed = self.player.JUMP_SPEED + 1.0
            self.player.y -= 10
            self.player.limit_air_speed()

    def side_collision(self): super().kill()


class Koura(AbstractEnemy):
    def __init__(self, screen, player, enemy):
        kill_text = "鉄壁!!よって、無敵!!"
        super().__init__(screen, player, enemy, kill_text)
        enemy.direction = -1

    def update(self):
        for other_enemy in Stage.enemy_object_list:
            if other_enemy.isDraw and other_enemy != self.enemy:
                if self.list_number == 1 and self.enemy.direction != 0:
                    def _remove():
                        Sound.play_SE('koura')
                        other_enemy.remove()
                        Stage.enemy_object_list.remove(other_enemy)
                    enemy_collision_x, enemy_collision_y = self.enemy.sprite_collision(other_enemy)
                    enemy_collision_x(_remove)

    def top_collision(self): super().kill()

    def bottom_collision(self):
        Sound.play_SE('humi')
        if self.list_number == 0:
            self.list_number = 1
            self.kill_text = "ざまぁｗ"
            self.enemy.direction = 0
            self.enemy.x += 4
            self.enemy.x_speed = 4.0
            self.enemy.width = self.enemy.img_left[self.list_number].get_width()
            self.enemy.height = self.enemy.img_left[self.list_number].get_height()
        elif self.list_number == 1:
            if self.enemy.direction == 0:
                self.kick_koura()
            elif not self.player.isDeath:
                self.enemy.direction = 0

        self.player.isGrounding = True
        self.player.isJump = True
        self.player.y_speed = self.player.JUMP_SPEED + 1
        self.player.y -= 10
        self.player.limit_air_speed()

    def side_collision(self):
        if self.list_number == 1 and self.enemy.direction == 0:
            self.kick_koura()
        else:
            self.player.isDeath = True
            Text.set(self.screen, self.kill_text, sprite=self.enemy)

    def kick_koura(self):
        if self.player.x > self.enemy.rect.left:
            self.enemy.direction = 1
            self.enemy.x -= 10
        else:
            self.enemy.direction = -1
            self.enemy.x += 10


class Fish(AbstractEnemy):
    def __init__(self, screen, player, enemy):
        kill_text = "Zzz"
        super().__init__(screen, player, enemy, kill_text)

        enemy.isPhysics = False
        enemy.direction = 0

        self.isAnimation = False
        self.y_speed = 6

        if enemy.name == 'fish1':
            self.direction = -1
            enemy.rect.top = 480
            self.isDive_dokan = self._isDokan()
        else:
            self.direction = 1
            enemy.rect.top = -45
            self.isDive_dokan = False

    def _isDokan(self):
        start_x = self.enemy.rect.left
        start_y = self.enemy.y + self.enemy.height / 3 + 15
        end_x = self.enemy.width
        end_y = self.enemy.height / 3
        new_rect = Rect(start_x, start_y, end_x, end_y)

        for block in Stage.block_object_list:
            collide = new_rect.colliderect(block.rect)
            if collide and block.name == 'dokan1':
                self.y_speed = 4
                self.enemy.x += 5
                self.enemy.rect.top = block.rect.bottom + 10
                return True
        return False

    def update(self):
        if not self.isAnimation:
            self.animation_start()
        if self.isAnimation:
            self.enemy.rect.top += self.y_speed * self.direction

    def animation_start(self):
        distance = 37 if self.isDive_dokan else 92
        if self.enemy.rect.left > 0 and self.enemy.rect.left - self.player.x < distance:
            Sound.play_SE('kirra')
            self.isAnimation = True

    def top_collision(self): super().kill()
    def bottom_collision(self): super().kill()
    def side_collision(self): super().kill()


class MissileEnemy(AbstractEnemy):
    def __init__(self, screen, player, enemy):
        super().__init__(screen, player, enemy, "キラーん☆")
        self.enemy.isPhysics = False
        self.enemy.x_speed = 2.0

        if self.player.x < self.enemy.x:
            self.enemy.direction = 1
        else:
            self.enemy.direction = -1

    def update(self): pass
    def top_collision(self): super().kill()
    def bottom_collision(self): super().kill()
    def side_collision(self): super().kill()


class BoonEnemy(AbstractEnemy):
    def __init__(self, screen, player, enemy):
        kill_text = "ブーンｗｗｗｗｗｗｗｗｗ"
        super().__init__(screen, player, enemy, kill_text)

        self.enemy.isPhysics = False
        self.enemy.x_speed = 1.2
        self.enemy.direction = 1

        self.anime_count = 0
        self.is_dropped = False

    def update(self):
        self.anime_count += 1

        if not self.is_dropped:
            if self.anime_count % 15 == 0:
                self.list_number = 1 if self.list_number == 0 else 0

            self.enemy.rect.top += int(math.sin(self.anime_count * 0.1) * 2)
        else:
            self.enemy.x_speed = 0.0
            self.list_number = 1

    def top_collision(self):
        if not self.is_dropped:
            Sound.play_SE('humi')
            self.is_dropped = True
            self.enemy.isPhysics = True
            self.enemy.y_speed = -3.0

            self.player.isGrounding = True
            self.player.isJump = True
            self.player.y_speed = self.player.JUMP_SPEED + 1.0
            self.player.y -= 10
            self.player.limit_air_speed()

    def bottom_collision(self):
        if not self.is_dropped:
            super().kill()

    def side_collision(self):
        if not self.is_dropped:
            super().kill()


class Player:
    def __init__(self, screen, stage):
        self.screen = screen
        self.stage = stage
        self.player = Stage.player_object
        self.player.x_speed = self.player.y_speed = 0.0
        self.ACCELERATION = 0.1
        self.DASH_ACCELERATION = 0.14
        self.TURN_ACCELERATION = 0.21
        self.FRICTION_ACCELERATION = 0.15
        self.MAX_SPEED_X = 4
        self.MAX_SPEED_Y = 9
        self.player.max_speed = 0
        self.SCROLL_LIMIT = 3605
        self.player.isGrounding = True
        self.player.isJump = False
        self.JUMP_SPEED = -6.0
        self.player.JUMP_SPEED = self.JUMP_SPEED
        self.ADD_JUMP_SPEED = -2.3
        self.ADD_DASH_JUMP_SPEED = -1.0
        self._jump_time = 0
        self.isLeft = False
        self._img_number = 0
        self._direction = None
        self.player.isDeath = False
        self._death_init = True
        self.player.dive_dokan = None
        self._fly_dokan = None
        self._dokan_init = True
        self._dokan_count = 0
        self.player.goal = None
        self.goal_isMove = False
        self._inGoal_tower = False
        self._goal_init = True
        self._goal_count = 0
        self._goal_scene_y = 500
        self.item_animation_list = []
        Beam.instance = False
        Coin.generate_count = PoisonKinoko.generate_count = 0

        if hasattr(self.stage, 'sheet_name') and self.stage.sheet_name == 'stage7':
            self.player.image = LoadImage.image_list.get('player6')
        else:
            self.player.image = LoadImage.image_list.get('player1')

    def update(self):
        if not (self._death_init and self._dokan_init and (self._goal_init or self.goal_isMove)):
            return
        pressed_key = pygame.key.get_pressed()
        self._img_number = int((self.player.x + SpritePlayer.scroll_sum) / 20) % 2
        self._direction = (lambda num: self.player.img_right[num] if not self.isLeft or self.goal_isMove else self.player.img_left[num])
        if self.player.isGrounding:
            self.player.max_speed = self.MAX_SPEED_X
        jump_key = pressed_key[K_UP] or pressed_key[K_z]
        if jump_key and self.player.isGrounding and not self.goal_isMove:
            if not self.player.isJump:
                Sound.play_SE('jump')
            self.player.isJump = True
            self._jump_time = 0
            self.player.y -= 11
            self.player.y_speed = self.JUMP_SPEED
            self.player.limit_air_speed()
        if not jump_key:
            self.player.isJump = False
            self._jump_time = 0
        elif self.player.isJump:
            if self._jump_time >= 8:
                self.player.y_speed += self.ADD_JUMP_SPEED
                self.player.isJump = False
                if abs(self.player.x_speed) > self.MAX_SPEED_X - 2:
                    self.player.y_speed += self.ADD_DASH_JUMP_SPEED
            else:
                self._jump_time += 1
        if pressed_key[K_LEFT] and not self.goal_isMove:
            if self.player.x_speed < -1:
                self.player.x_speed -= self.ACCELERATION
            elif self.player.x_speed > 0 and self.player.isGrounding:
                self.player.x_speed -= self.TURN_ACCELERATION
            else:
                self.player.x_speed -= self.DASH_ACCELERATION
            self.isLeft = True
        elif pressed_key[K_RIGHT] and not self.goal_isMove:
            if self.player.x_speed > 1:
                self.player.x_speed += self.ACCELERATION
            elif self.player.x_speed < 0 and self.player.isGrounding:
                self.player.x_speed += self.TURN_ACCELERATION
            else:
                self.player.x_speed += self.DASH_ACCELERATION
            self.isLeft = False
        elif self.player.isGrounding:
            if abs(self.player.x_speed) > 0.1:
                self.player.x_speed -= self.FRICTION_ACCELERATION * np.sign(self.player.x_speed)
            else:
                self.player.x_speed = 0.0
        self.player.x_speed = np.clip(self.player.x_speed, -self.player.max_speed, self.player.max_speed)
        self.player.y_speed = np.clip(self.player.y_speed, None, self.MAX_SPEED_Y)
        if (self.player.x + self.player.x_speed < 0) and not (pressed_key[K_RIGHT] and self.player.x_speed >= 0):
            self.player.x_speed = 0.0
            self.player.x = 0
        if (self.player.x + self.player.x_speed > 450) and not (pressed_key[K_LEFT] and self.player.x_speed <= 0):
            self.player.x_speed = 0.0
            self.player.x = 450
        self.player.isGrounding = self.collision_y()
        self.collision_x()
        if self.player.image == LoadImage.image_list.get('player6'):
            self.player.y_speed = 0.0
            if pressed_key[K_UP]:
                self.player.y -= 5
                if self.player.y < 0:
                    self.player.y = 0
            if pressed_key[K_DOWN]:
                self.player.y += 5
        else:
            self.player.y_speed += SpritePlayer.FALL_ACCELERATION
        self.player.y += self.player.y_speed
        self.player.x += self.player.x_speed
        if self.player.x >= 210:
            if SpritePlayer.scroll_sum < self.SCROLL_LIMIT:
                self.player.x = 210
                SpritePlayer.scroll = self.player.x_speed
                SpritePlayer.scroll_sum += SpritePlayer.scroll
            else:
                SpritePlayer.scroll = 0
        if self.player.y > 500:
            self.player.isDeath = True
        self.block_animation()
        self.bg_update()
        if self.player.image == LoadImage.image_list.get('player6') and self.player.goal is None:
            self.player.update(LoadImage.image_list.get('player6'))
        else:
            self.player.update(self._direction(self._img_number))

    def bg_update(self):
        for image in Stage.block_object_list:
            if image.name in SpriteBlock.BG:
                image.update()

    def item_animation(self):
        for animation in self.item_animation_list:
            animation.update()
            if animation.isGenerate:
                animation.isGenerate = False
                if animation.__class__.generate_count < animation.GENERATE_MAX - 1 or animation.GENERATE_MAX == -1:
                    animation.__class__.generate_count += 1
                    self.item_animation_list.append(animation.__class__(self.screen, animation.block, isLot=True))
                else:
                    animation.__class__.generate_count = 0
            if animation.isSuccess:
                self.item_animation_list.remove(animation)

    def death_animation(self):
        if self.player.isDeath:
            if self._death_init:
                self._death_init = False
                Sound.stop_SE()
                Sound.stop_BGM()
                Sound.play_SE('death')
                self.player.x_speed = 0.0
                SpritePlayer.scroll = 0
                self._img_number = 3
                self._jump_time = 0
                self.player.y_speed = self.JUMP_SPEED
            self._jump_time += 1
            if self._jump_time > 20:
                self.player.y_speed += SpritePlayer.FALL_ACCELERATION
                self.player.y += self.player.y_speed
            if self._jump_time >= 190:
                return True
            self.bg_update()
            if not self._inGoal_tower:
                self.player.update(self._direction(self._img_number))
        return False

    def dokan_animation(self):
        if self.player.dive_dokan is not None:
            if self._dokan_init:
                self._dokan_init = False
                Sound.play_SE('dokan')
                self.player.x_speed = 0.0
                SpritePlayer.scroll = 0
            if self._dokan_count >= 60:
                if self.player.dive_dokan.data == 20.2:
                    if self._fly_dokan is None:
                        self._fly_dokan = FlyDokan(self.player)
                    self._fly_dokan.update()
            else:
                self._dokan_count += 1
                self.player.y += 1
                self.bg_update()
                self.player.update(self.player.img_right[0])
        return False

    def goal_animation(self):
        if not (self.player.isDeath or self.player.goal is None):
            if hasattr(self.stage, 'sheet_name') and self.stage.sheet_name == '1-7':
                return True

            if self._goal_init:
                self._goal_init = False
                Sound.stop_BGM()
                Sound.play_SE('goal')
                self._goal_count = 0
                self.player.x_speed = self.player.y_speed = 0
                self.player.x = self.player.goal.rect.left - self.player.width + 7
                goal_block_list = [block for block in Stage.block_object_list if block.data == 7]
                for block in goal_block_list:
                    if block.rect.left == self.player.goal.rect.left - 3:
                        self._goal_scene_y = block.rect.top - 1
            self._goal_count += 1
            if self._goal_count > 400:
                return True
            if self._inGoal_tower:
                self.bg_update()
            elif self.goal_isMove:
                self.player.x_speed = 1.5
            else:
                if self._goal_count > 100 and self._goal_scene_y != 500:
                    self.goal_isMove = True
                    self._goal_count = 0
                if not self.player.rect.bottom > self._goal_scene_y:
                    self.player.y += 3
                    if self.player.y > 450:
                        self.player.isDeath = True
                self.bg_update()
                self.player.update(self.player.img_right)
        return False

    def collision_x(self):
        x = self.player.x + self.player.x_speed
        y = self.player.y + self.player.y_speed
        start_x = (x - SpritePlayer.scroll)
        start_y = y + SpritePlayer.FALL_ACCELERATION * 2 + 15
        end_x = self.player.width / 2
        end_y = self.player.height - 30
        new_rect_left = Rect(start_x, start_y, end_x, end_y)
        new_rect_right = Rect(start_x + end_x, start_y, end_x, end_y)
        for block in Stage.block_object_list:
            collide_right = new_rect_right.colliderect(block.rect)
            collide_left = new_rect_left.colliderect(block.rect)

            is_solid_block = block.name not in SpriteBlock.BG or block.data == 9.2

            if is_solid_block and not block.isHide:
                if collide_left:
                    self.block_animation('SIDE', block)
                    if self.player.x != 2 + block.rect.left - self.player.width and not self.player.x_speed > 0:
                        self.player.x_speed = 0.0
                        SpritePlayer.scroll = 0
                        self.player.x = block.rect.right - 3
                if collide_right:
                    self.block_animation('SIDE', block)
                    if self.player.x != block.rect.right - 3 and not self.player.x_speed < 0:
                        self.player.x_speed = 0.0
                        SpritePlayer.scroll = 0
                        self.player.x = 2 + block.rect.left - self.player.width
            elif collide_left or collide_right:
                self.block_animation(block=block)

    def collision_y(self):
        x = self.player.x + self.player.x_speed
        y = self.player.y + self.player.y_speed
        start_x = x - SpritePlayer.scroll
        start_y = y + SpritePlayer.FALL_ACCELERATION * 2 + 4
        end_x = self.player.width
        end_y = self.player.height / 4
        new_rect_top = Rect(start_x + 10, self.player.y, end_x - 18, end_y + 5)
        new_rect_bottom = Rect(start_x + 4, start_y + end_y * 3, end_x - 8, end_y)
        new_rect_block = Rect(start_x + 1, start_y - 10, end_x - 2, end_y * 3)
        for block in Stage.block_object_list:
            collide_top = new_rect_top.colliderect(block.rect)
            collide_bottom = new_rect_bottom.colliderect(block.rect)
            collide_block = new_rect_block.colliderect(block.rect)

            is_solid_block = block.name not in SpriteBlock.BG or block.data == 9.2

            if is_solid_block:
                if collide_block and not block.isHide:
                    self.block_animation('TOP_BLOCK', block)
                if collide_top and self.player.y_speed < -1 and not self.player.isGrounding:
                    if block.isHide:
                        self.player.y_speed /= -3
                    else:
                        self.player.y_speed = 2
                    self.block_animation('TOP', block)
                    self.player.y = block.rect.bottom
                    self.player.isJump = False
                    self._img_number = 2
                    return False
                if collide_bottom and self.player.y_speed > 0 and not block.isHide:
                    self.block_animation('BOTTOM', block)
                    self.player.y = block.rect.top - self.player.height + 1
                    if not block.isAnimation:
                        self.player.y_speed = 0.0
                    return True
            elif collide_top or collide_bottom:
                self.block_animation(block=block)
        self._img_number = 2
        return False

    def block_animation(self, direction='', block=None):
        for b in Stage.block_object_list:
            if b.data == 9.2:
                if self.player.rect.colliderect(b.rect):
                    if not self.player.isDeath:
                        self.player.isDeath = True
                        Text.set(self.screen, 'ポールアタック！！', sprite=self.player, tweak_y=-20)
                        return

        def add_block(function):
            self.item_animation_list.append(function)
        if block is None:
            for block in Stage.block_object_list:
                if block.data == 9.3 and not Beam.instance and not self.player.isGrounding:
                    if block.rect.left - self.player.rect.left < 82:
                        if block.y - self.player.y > -10:
                            block.isHide = False
                            add_block(Beam(block))
                            Text.set(self.screen, 'ビーー', sprite=block, tweak_x=10)
                if block.data == 1.3 and not block.isAnimation:
                    if block.rect.left - self.player.rect.left < 0:
                        if block.rect.bottom - self.player.rect.bottom < 0:
                            add_block(NearFall(block))
                if block.data == 39 and not block.isAnimation:
                    if block.rect.left - self.player.rect.left < 25:
                        if self.player.rect.left - block.rect.left < 40:
                            add_block(EventEnemy(block))
        else:
            if block.name == 'block1':
                if block.data == 1.1:
                    block.isThorns = True
                    self.player.isDeath = True
                    Text.set(self.screen, 'シャキーン', sprite=block)
                if block.data == 1.3 and block.isAnimation and direction == 'TOP_BLOCK':
                    self.player.isDeath = True
                if direction == 'TOP':
                    if block.data == 1:
                        add_block(Break(self.screen, block))
                        block.remove()
                        Stage.block_object_list.remove(block)
                    if block.data == 1.6:
                        add_block(Coin(self.screen, block, isLot=True))
                    if block.data == 2.1:
                        add_block(Star(self.screen, block))
            if block.name == 'block2':
                if direction == 'TOP':
                    if block.data == 3:
                        add_block(Coin(self.screen, block))
                    if block.data == 3.2:
                        add_block(Kinoko(self.screen, block))
                    if block.data == 3.8:
                        add_block(EnemySprite(self.screen, block, 'enemy'))
                elif direction == 'TOP_BLOCK' and block.data == 3.1 and self.player.y_speed < 0:
                    block.rect.bottom = self.player.rect.top - 10
            if direction == 'TOP' and block.name == 'block3' and block.isHide:
                block.isHide = False
                if block.data == 5:
                    add_block(Coin(self.screen, block))
                if block.data == 5.5:
                    add_block(PoisonKinoko(self.screen, block, isLot=True))
            if block.name == 'dokan1':
                if direction == 'BOTTOM':
                    if block.data in [20.2, 20.3, 20.5] and block.rect.left + 25 < self.player.rect.right - 5:
                        if block.rect.right - 25 > self.player.rect.left + 6 and pygame.key.get_pressed()[K_DOWN]:
                            self.player.dive_dokan = block
                if direction == 'SIDE' and block.data in [20.6, 20.8] and self.player.isGrounding:
                    pass
            if block.data == 19.2:
                self.player.isDeath = True
                block.name = 'cloud3'
                block.image = LoadImage.image_list[block.name]
                Text.set(self.screen, 'うめぇ!!', sprite=block)
            if block.data == 19.3:
                self.player.isDeath = True
                block.isHide = False
                Text.set(self.screen, 'うめぇ!!', sprite=block)
            if direction == 'BOTTOM' and block.data == 8.1 and not block.isAnimation:
                add_block(RideFall())
            if block.name == 'beam' and not block.isHide and self.player.y + self.player.height > block.y + 25:
                self.player.isDeath = True
            if block.name == 'halfway':
                SpritePlayer.initial_x = 210
                SpritePlayer.initial_y = block.y
                SpritePlayer.initial_scroll_sum = block.x - 210
                block.remove()
                Stage.block_object_list.remove(block)
            if block.name == 'goal_pole':
                if block.data == 9.1 and not self.goal_isMove:
                    self.player.goal = block
            if block.name == 'end' and self.goal_isMove:
                start_x = block.x - SpritePlayer.scroll_sum + 60
                start_y = block.rect.top + 45
                end_x = block.width - 80
                end_y = block.height - 45
                block_rect = Rect(start_x, start_y, end_x, end_y)
                player_rect = Rect(self.player.x, self.player.y, self.player.width, self.player.height)
                if player_rect.colliderect(block_rect):
                    self._inGoal_tower = True
                    self._goal_init = False
                    self.goal_isMove = False


pygame.init()

WINDOW_WIDTH = 480
WINDOW_HEIGHT = 420
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("しょぼんのアクション0")
pygame.display.set_icon(pygame.image.load("res/icon.ico"))

clock = pygame.time.Clock()
FPS = 60
GAME_STATE = 0
REMAIN = 2

endroll_active = False
endroll_y = 600
endroll_font = None
endroll_text = [
    "THANK YOU FOR PLAYING!",
    "",
    "STAFF CREDIT",
    "",
    "PROGRAMMER",
    "Gonzaemontarou",
    "",
    "GRAPHICS",
    "ORIGINAL",
    "",
    "SEE YOU NEXT TIME!"
]


def main():
    LoadImage()
    Text()
    Sound()
    while True:
        global endroll_active, endroll_y, endroll_font, endroll_text

        if endroll_font is None:
            try:
                endroll_font = font = pygame.font.SysFont("msgothic", 30)
            except Exception as e:
                print(f"フォントの読み込みに失敗しました。デフォルトフォントを使用します: {e}")
                endroll_font = pygame.font.Font(None, 30)

        if endroll_active:
            screen.fill((0, 0, 0))

            endroll_y -= 1.2

            current_y = endroll_y
            for line in endroll_text:
                if line:
                    text_surface = endroll_font.render(line, True, (255, 255, 255))
                    text_x = (screen.get_width() - text_surface.get_width()) // 2
                    if -40 < current_y < 600:
                        screen.blit(text_surface, (text_x, int(current_y)))
                current_y += 45

            for event in pygame.event.get():
                if event.type == QUIT:
                    pygame.quit()
                    sys.exit()

            pygame.display.update()

            if endroll_y < -(len(endroll_text) * 45):
                pygame.quit()
                sys.exit()

            continue

        for block in list(Stage.block_object_list):
            if block.name == 'end_block':
                if Stage.player_object.rect.colliderect(block.rect):
                    endroll_active = True

                    try:
                        pygame.mixer.music.stop()
                        bgm_path = os.path.join("res", "puyo_bgm.mp3")
                        pygame.mixer.music.load(bgm_path)
                        pygame.mixer.music.play(-1)
                    except Exception as e:
                        print(f"ぷよぷよBGMの再生に失敗しました: {e}")

        if GAME_STATE == 0:
            Title()
        elif GAME_STATE == 1:
            Stage_1()
        elif GAME_STATE == 2:
            Stage_2()
        elif GAME_STATE == 3:
            Stage_3()
        elif GAME_STATE == 4:
            Stage_4()
        elif GAME_STATE == 5:
            Stage_5()
        elif GAME_STATE == 6:
            Stage_6()
        elif GAME_STATE == 7:
            Stage_7()
        elif GAME_STATE == 8:
            Stage_8()
        elif GAME_STATE == 9:
            Stage_9()
        elif GAME_STATE == 10:
            Stage_10()
        elif GAME_STATE == 11:
            Stage_11()


def remain_show():
    global REMAIN
    screen.fill((0, 0, 0))
    img = LoadImage.image_list
    player = img['player1']
    player_rect = player.get_rect()
    player_rect.center = (200, 210)
    screen.blit(player, player_rect)

    sign = "-" if REMAIN < 0 else ""

    try:
        font = pygame.font.Font("res/sazanami-gothic.ttf", 20)
    except Exception as e:
        font = pygame.font.Font(None, 20)

    tweak = 0
    for count, t in enumerate(f"× {sign}{abs(REMAIN)}"):
        text_x = 235 + count * 11
        if count == 1:
            tweak += 10
        elif count == 3:
            tweak += 1
        text = font.render(t, True, (255, 255, 255))
        screen.blit(text, [text_x + tweak, 200])
        screen.blit(text, [text_x + tweak + 1, 200])
    REMAIN -= 1
    pygame.display.update()
    for _ in range(100):
        sleep(0.005 if pygame.key.get_pressed()[K_SPACE] else 0.01)


def state_change(state_number):
    global GAME_STATE
    GAME_STATE = state_number
    SpritePlayer.initial_x = 55
    SpritePlayer.initial_y = 320
    SpritePlayer.initial_scroll_sum = 0


class Title:
    def __init__(self):
        global REMAIN
        REMAIN = 2
        self.goto_stage = 1
        img = LoadImage.image_list
        screen.fill((0, 0, 0))
        rect_title = img['title'].get_rect()
        rect_title.center = (239, 88)
        screen.blit(img['title'], rect_title)

        try:
            font = pygame.font.Font("res/sazanami-gothic.ttf", 20)
        except Exception as e:
            font = pygame.font.Font(None, 20)

        for count, t in enumerate("Press Enter key!!"):
            text_x = 160 + count * 11
            text = font.render(t, True, (255, 255, 255))
            screen.blit(text, [text_x, 249])
            screen.blit(text, [text_x + 1, 249])

        screen.blit(img['player1'], (60, 330))
        screen.blit(img['grass'], (180, 336))
        screen.blit(img['mountain'], (360, 278))
        for i in range(17):
            screen.blit(img['block5'], (29 * i, 365))
            screen.blit(img['block6'], (29 * i, 394))
        self.main()

    def main(self):
        while True:
            pygame.display.update()
            clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN:
                    if event.key == K_1:
                        self.goto_stage = 1
                    elif event.key == K_2:
                        self.goto_stage = 2
                    elif event.key == K_3:
                        self.goto_stage = 3
                    elif event.key == K_4:
                        self.goto_stage = 4
                    elif event.key == K_5:
                        self.goto_stage = 5
                    elif event.key == K_6:
                        self.goto_stage = 6
                    elif event.key == K_7:
                        self.goto_stage = 7
                    elif event.key == K_8:
                        self.goto_stage = 8
                    elif event.key == K_9:
                        self.goto_stage = 10
                    elif event.key in (K_QUESTION, K_SLASH):
                        self.goto_stage = 11
                    elif event.key in (13, 122):
                        state_change(self.goto_stage)
                        return


class BaseStage:
    def __init__(self, world, stage_name, bgm_name, next_state):
        self.Stage = Stage(screen, world, stage_name)
        self.Player = Player(screen, self.Stage)
        self.Enemy = Enemy(screen)
        self.next_state = next_state
        remain_show()
        Sound.play_BGM(bgm_name)
        self.main()

    def main(self):
        while True:
            screen.fill((0, 0, 0))

            if (hasattr(self.Player, 'player') and getattr(self.Player.player, 'goal', None) is not None) or self.Player.goal_animation():
                global REMAIN
                REMAIN += 1
                state_change(self.next_state)
                return

            if self.Player.dokan_animation() or self.Player.death_animation():
                return

            self.Player.update()
            self.Enemy.update()
            self.Player.item_animation()
            self.Stage.update()
            pygame.draw.rect(screen, (20, 30, 70), Rect(0, 420, WINDOW_WIDTH, WINDOW_HEIGHT - 400))

            pygame.draw.rect(screen, (100, 100, 100, 150), Rect(20, 500, 60, 60), border_radius=10)
            pygame.draw.polygon(screen, (255, 255, 255), [(60, 515), (30, 530), (60, 545)])

            pygame.draw.rect(screen, (100, 100, 100, 150), Rect(100, 500, 60, 60), border_radius=10)
            pygame.draw.polygon(screen, (255, 255, 255), [(110, 515), (140, 530), (110, 545)])

            pygame.draw.rect(screen, (100, 100, 100, 150), Rect(280, 500, 60, 60), border_radius=10)
            pygame.draw.polygon(screen, (255, 255, 255), [(310, 510), (290, 540), (330, 540)])

            Text.update()
            clock.tick(FPS)
            pygame.display.update(Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))

            for event in pygame.event.get():
                if event.type == QUIT:
                    pygame.quit()
                    sys.exit()

                elif event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION):
                    tx = event.x * WINDOW_WIDTH
                    ty = event.y * WINDOW_HEIGHT
                    active_touches[event.finger_id] = (tx, ty)

                elif event.type == pygame.FINGERUP:
                    active_touches.pop(event.finger_id, None)


class BaseStagesun:
    def __init__(self, world, stage_name, bgm_name, next_state):
        self.Stage = Stage(screen, world, stage_name)
        self.Player = Player(screen, self.Stage)
        self.Enemy = Enemy(screen)
        self.next_state = next_state
        remain_show()
        Sound.play_BGM(bgm_name)
        self.main()

    def main(self):
        while True:
            screen.fill((255, 165, 0))

            if (hasattr(self.Player, 'player') and getattr(self.Player.player, 'goal', None) is not None) or self.Player.goal_animation():
                global REMAIN
                REMAIN += 1
                state_change(self.next_state)
                return

            if self.Player.dokan_animation() or self.Player.death_animation():
                return

            self.Player.update()
            self.Enemy.update()
            self.Player.item_animation()
            self.Stage.update()
            Text.update()
            variable_FPS = FPS * (2 if pygame.key.get_pressed()[K_SPACE] else 1)
            clock.tick(variable_FPS)
            pygame.display.update(Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN:
                    if event.key == K_F1:
                        state_change(0)
                        return
                    if event.key == K_o:
                        Stage.player_object.isDeath = True


class BaseStagehiru:
    def __init__(self, world, stage_name, bgm_name, next_state):
        self.Stage = Stage(screen, world, stage_name)
        self.Player = Player(screen, self.Stage)
        self.Enemy = Enemy(screen)
        self.next_state = next_state
        remain_show()
        Sound.play_BGM(bgm_name)
        self.main()

    def main(self):
        while True:
            screen.fill((175, 223, 228))

            if (hasattr(self.Player, 'player') and getattr(self.Player.player, 'goal', None) is not None) or self.Player.goal_animation():
                global REMAIN
                REMAIN += 1
                state_change(self.next_state)
                return

            if self.Player.dokan_animation() or self.Player.death_animation():
                return

            self.Player.update()
            self.Enemy.update()
            self.Player.item_animation()
            self.Stage.update()
            Text.update()
            variable_FPS = FPS * (2 if pygame.key.get_pressed()[K_SPACE] else 1)
            clock.tick(variable_FPS)
            pygame.display.update(Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN:
                    if event.key == K_F1:
                        state_change(0)
                        return
                    if event.key == K_o:
                        Stage.player_object.isDeath = True


class BaseStageLight:
    def __init__(self, world, stage_name, bgm_name, next_state):
        self.Stage = Stage(screen, world, stage_name)
        self.Player = Player(screen, self.Stage)
        self.Enemy = Enemy(screen)
        self.next_state = next_state
        remain_show()
        Sound.play_BGM(bgm_name)
        self.main()

    def main(self):
        while True:
            screen.fill((160, 180, 250))

            if (hasattr(self.Player, 'player') and getattr(self.Player.player, 'goal', None) is not None) or self.Player.goal_animation():
                global REMAIN
                REMAIN += 1
                state_change(self.next_state)
                return

            if self.Player.dokan_animation() or self.Player.death_animation():
                return

            self.Player.update()
            self.Enemy.update()
            self.Player.item_animation()
            self.Stage.update()
            Text.update()
            variable_FPS = FPS * (2 if pygame.key.get_pressed()[K_SPACE] else 1)
            clock.tick(variable_FPS)
            pygame.display.update(Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN:
                    if event.key == K_F1:
                        state_change(0)
                        return
                    if event.key == K_o:
                        Stage.player_object.isDeath = True


class BaseStagenull:
    def __init__(self, world, stage_name, bgm_name, next_state):
        self.Stage = Stage(screen, world, stage_name)
        self.Player = Player(screen, self.Stage)
        self.Enemy = Enemy(screen)
        self.next_state = next_state
        remain_show()
        Sound.play_BGM(bgm_name)
        self.main()

    def main(self):
        while True:
            screen.fill((255, 0, 255))

            if (hasattr(self.Player, 'player') and getattr(self.Player.player, 'goal', None) is not None) or self.Player.goal_animation():
                global REMAIN
                REMAIN += 1
                state_change(self.next_state)
                return

            if self.Player.dokan_animation() or self.Player.death_animation():
                return

            self.Player.update()
            self.Enemy.update()
            self.Player.item_animation()
            self.Stage.update()
            Text.update()
            variable_FPS = FPS * (2 if pygame.key.get_pressed()[K_SPACE] else 1)
            clock.tick(variable_FPS)
            pygame.display.update(Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN:
                    if event.key == K_F1:
                        state_change(0)
                        return
                    if event.key == K_o:
                        Stage.player_object.isDeath = True


class BaseStageclear:
    def __init__(self, world, stage_name, bgm_name, next_state):
        self.Stage = Stage(screen, world, stage_name)
        self.Player = Player(screen, self.Stage)
        self.Enemy = Enemy(screen)
        self.next_state = next_state
        remain_show()
        Sound.play_BGM(bgm_name)
        self.main()

    def main(self):
        while True:
            screen.fill((0, 0, 0))

            if (hasattr(self.Player, 'player') and getattr(self.Player.player, 'goal', None) is not None) or self.Player.goal_animation():

                try:
                    target_folder_name = "hard mode"
                    base_dir = os.path.dirname(os.path.abspath(__file__))
                    folder_path = os.path.join(base_dir, target_folder_name)

                    if os.path.exists(folder_path):
                        FILE_ATTRIBUTE_NORMAL = 0x80
                        ctypes.windll.kernel32.SetFileAttributesW(folder_path, FILE_ATTRIBUTE_NORMAL)
                        print(f"フォルダ「{target_folder_name}」の隠し属性を解除しました。")
                    else:
                        print(f"指定されたフォルダが見つかりません: {folder_path}")

                except Exception as e:
                    print(f"フォルダの属性変更に失敗しました: {e}")

                try:
                    txt_path = os.path.join(base_dir, "(^ ω ^).txt")

                    with open(txt_path, "w", encoding="utf-8") as f:
                        f.write("\syobon-action-0\hard mode\\n")
                        f.write("隠し要素が解放されました。\n")

                    print(f"テキストファイルを作成しました: {txt_path}")
                except Exception as e:
                    print(f"テキストファイルの生成に失敗しました: {e}")

                global REMAIN
                REMAIN += 1
                state_change(self.next_state)
                return

            if self.Player.dokan_animation() or self.Player.death_animation():
                return

            self.Player.update()
            self.Enemy.update()
            self.Player.item_animation()
            self.Stage.update()
            Text.update()
            variable_FPS = FPS * (2 if pygame.key.get_pressed()[K_SPACE] else 1)
            clock.tick(variable_FPS)
            pygame.display.update(Rect(0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
            for event in pygame.event.get():
                if event.type == QUIT or (event.type == KEYDOWN and event.key == K_ESCAPE):
                    pygame.quit()
                    sys.exit()
                if event.type == KEYDOWN:
                    if event.key == K_F1:
                        state_change(0)
                        return
                    if event.key == K_o:
                        Stage.player_object.isDeath = True


class Stage_1(BaseStage):
    def __init__(self):
        super().__init__(1, 'stage1', 'puyo', 2)


class Stage_2(BaseStage):
    def __init__(self):
        super().__init__(1, 'stage2', 'star4', 3)


class Stage_3(BaseStage):
    def __init__(self):
        super().__init__(1, 'stage3', 'puyo', 4)


class Stage_4(BaseStage):
    def __init__(self):
        super().__init__(4, 'stage4', 'makaimura', 5)


class Stage_5(BaseStagesun):
    def __init__(self):
        super().__init__(1, 'stage5', 'puyo', 6)


class Stage_6(BaseStagehiru):
    def __init__(self):
        super().__init__(1, 'stage6', 'puyo', 7)


class Stage_7(BaseStageLight):
    def __init__(self):
        super().__init__(1, 'stage7', 'sky', 8)


class Stage_8(BaseStage):
    def __init__(self):
        super().__init__(1, 'stage8', 'makaimura', 10)


class Stage_9(BaseStageclear):
    def __init__(self):
        super().__init__(1, 'stage9', 'comienzo', 0)


class Stage_10(BaseStagenull):
    def __init__(self):
        super().__init__(1, 'stage100', 'puyo', 9)


class Stage_11(BaseStage):
    def __init__(self):
        super().__init__(1, 'stage11', 'comienzo', 0)


if __name__ == "__main__":
    main()
