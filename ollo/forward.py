def forward(w, x, y):
    return w[-1] + sum(w[j+3]*max(0, w[j]*x+w[j+1]*y+w[j+2]) for j in range(0, len(w)-1, 4))
