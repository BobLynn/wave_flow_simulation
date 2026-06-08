import sys, pygame
pygame.init()
size = width, height = 1440, 900
speed = [1, 1]
white = 255, 255, 255
black = 0,0,0
pink = 245,152,177
screen = pygame.display.set_mode(size)
ball = pygame.image.load("./Kirby_Nintendo.png")
ballrect = ball.get_rect()
while 1:
    for event in pygame.event.get():
        if event.type == pygame.QUIT: sys.exit()
    ballrect = ballrect.move(speed)
    if ballrect.left < 0 or ballrect.right > width:
        speed[0] = -speed[0]
    if ballrect.top < 0 or ballrect.bottom > height:
        speed[1] = -speed[1]
    screen.fill(pink)
    screen.blit(ball, ballrect)
    pygame.display.flip()