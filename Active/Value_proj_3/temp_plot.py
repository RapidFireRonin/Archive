import matplotlib.pyplot as plt  
import numpy as np  
np.random.seed(42)  
x = np.random.rand(50)  
y = np.random.rand(50)  
fig, ax = plt.subplots()  
ax.scatter(x, y)  
for i in range(len(x)):  
     ax.text(x[i], y[i], str(i), fontsize=9, ha='right')  
ax.set_xlabel('X')  
ax.set_ylabel('Y')  
ax.set_title('Scatterplot with Labels')  
ax.grid(True)  
plt.show() 
