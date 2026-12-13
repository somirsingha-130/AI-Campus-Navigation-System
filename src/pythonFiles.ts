import mainPy from "../AI_Campus_Navigation/main.py?raw";
import campusMapPy from "../AI_Campus_Navigation/campus_map.py?raw";
import algorithmsPy from "../AI_Campus_Navigation/algorithms.py?raw";
import visualizationPy from "../AI_Campus_Navigation/visualization.py?raw";
import comparisonPy from "../AI_Campus_Navigation/comparison.py?raw";
import requirementsTxt from "../AI_Campus_Navigation/requirements.txt?raw";
import readmeMd from "../AI_Campus_Navigation/README.md?raw";

export interface PythonProjectFile {
  filename: string;
  path: string;
  role: string;
  content: string;
}

export const PYTHON_PROJECT_FILES: PythonProjectFile[] = [
  {
    filename: "main.py",
    path: "AI_Campus_Navigation/main.py",
    role: "Application loop, event dispatch, and animation timing",
    content: mainPy,
  },
  {
    filename: "campus_map.py",
    path: "AI_Campus_Navigation/campus_map.py",
    role: "12-node campus adjacency list, meter coordinates, and graph validation",
    content: campusMapPy,
  },
  {
    filename: "algorithms.py",
    path: "AI_Campus_Navigation/algorithms.py",
    role: "BFS, DFS, Dijkstra, Uniform Cost Search, A*, and alternative routes",
    content: algorithmsPy,
  },
  {
    filename: "visualization.py",
    path: "AI_Campus_Navigation/visualization.py",
    role: "Pygame dashboard, dropdowns, animated graph canvas, and comparison table",
    content: visualizationPy,
  },
  {
    filename: "comparison.py",
    path: "AI_Campus_Navigation/comparison.py",
    role: "5-algorithm benchmark runner and Matplotlib comparison chart",
    content: comparisonPy,
  },
  {
    filename: "requirements.txt",
    path: "AI_Campus_Navigation/requirements.txt",
    role: "Python package dependencies (pygame, matplotlib)",
    content: requirementsTxt,
  },
  {
    filename: "README.md",
    path: "AI_Campus_Navigation/README.md",
    role: "Windows & VS Code installation and execution instructions",
    content: readmeMd,
  },
];
