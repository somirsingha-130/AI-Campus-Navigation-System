export type CampusLocation =
  | "Main Gate"
  | "Administrative Building"
  | "Academic Building A"
  | "Academic Building B"
  | "Computer Science Department"
  | "Library"
  | "Science Laboratory"
  | "Cafeteria"
  | "Auditorium"
  | "Student Dormitory"
  | "Playground"
  | "Parking Area";

export const CAMPUS_LOCATIONS: CampusLocation[] = [
  "Main Gate",
  "Administrative Building",
  "Academic Building A",
  "Academic Building B",
  "Computer Science Department",
  "Library",
  "Science Laboratory",
  "Cafeteria",
  "Auditorium",
  "Student Dormitory",
  "Playground",
  "Parking Area",
];

export const SHORT_LABELS: Record<CampusLocation, string> = {
  "Main Gate": "Gate",
  "Administrative Building": "Admin",
  "Academic Building A": "Acad A",
  "Academic Building B": "Acad B",
  "Computer Science Department": "CS Dept",
  Library: "Library",
  "Science Laboratory": "Sci Lab",
  Cafeteria: "Cafeteria",
  Auditorium: "Auditorium",
  "Student Dormitory": "Dormitory",
  Playground: "Playground",
  "Parking Area": "Parking",
};

export const CAMPUS_COORDS: Record<CampusLocation, { x: number; y: number }> = {
  "Main Gate": { x: 105, y: 515 },
  "Parking Area": { x: 110, y: 325 },
  "Administrative Building": { x: 270, y: 470 },
  Auditorium: { x: 265, y: 255 },
  Playground: { x: 435, y: 545 },
  Library: { x: 445, y: 360 },
  "Academic Building A": { x: 445, y: 165 },
  Cafeteria: { x: 625, y: 445 },
  "Academic Building B": { x: 635, y: 225 },
  "Computer Science Department": { x: 765, y: 115 },
  "Science Laboratory": { x: 775, y: 315 },
  "Student Dormitory": { x: 770, y: 515 },
};

export interface CampusEdge {
  u: CampusLocation;
  v: CampusLocation;
  distance: number;
}

export const CAMPUS_EDGES: CampusEdge[] = [
  { u: "Main Gate", v: "Parking Area", distance: 215 },
  { u: "Main Gate", v: "Administrative Building", distance: 190 },
  { u: "Main Gate", v: "Playground", distance: 370 },
  { u: "Parking Area", v: "Auditorium", distance: 185 },
  { u: "Parking Area", v: "Administrative Building", distance: 235 },
  { u: "Administrative Building", v: "Auditorium", distance: 230 },
  { u: "Administrative Building", v: "Library", distance: 225 },
  { u: "Administrative Building", v: "Playground", distance: 200 },
  { u: "Auditorium", v: "Academic Building A", distance: 215 },
  { u: "Auditorium", v: "Library", distance: 225 },
  { u: "Academic Building A", v: "Library", distance: 210 },
  { u: "Academic Building A", v: "Academic Building B", distance: 215 },
  { u: "Academic Building A", v: "Computer Science Department", distance: 360 },
  { u: "Library", v: "Academic Building B", distance: 250 },
  { u: "Library", v: "Cafeteria", distance: 215 },
  { u: "Library", v: "Playground", distance: 205 },
  { u: "Academic Building B", v: "Computer Science Department", distance: 185 },
  { u: "Academic Building B", v: "Science Laboratory", distance: 180 },
  { u: "Academic Building B", v: "Cafeteria", distance: 240 },
  { u: "Computer Science Department", v: "Science Laboratory", distance: 215 },
  { u: "Science Laboratory", v: "Cafeteria", distance: 220 },
  { u: "Science Laboratory", v: "Student Dormitory", distance: 220 },
  { u: "Cafeteria", v: "Playground", distance: 235 },
  { u: "Cafeteria", v: "Student Dormitory", distance: 180 },
  { u: "Playground", v: "Student Dormitory", distance: 375 },
];

export const CAMPUS_ZONES = [
  { name: "Central Academic Quad", x: 350, y: 220, w: 220, h: 170, kind: "quad" as const },
  { name: "Athletic Grounds", x: 340, y: 495, w: 190, h: 95, kind: "field" as const },
  { name: "North Tech Lawn", x: 540, y: 95, w: 255, h: 110, kind: "quad" as const },
  { name: "West Visitor Plaza", x: 70, y: 390, w: 145, h: 155, kind: "plaza" as const },
];

export function straightLineDistance(a: CampusLocation, b: CampusLocation): number {
  const pa = CAMPUS_COORDS[a];
  const pb = CAMPUS_COORDS[b];
  return Math.hypot(pb.x - pa.x, pb.y - pa.y);
}

export function buildAdjacencyList(): Record<CampusLocation, Array<{ node: CampusLocation; distance: number }>> {
  const adj = {} as Record<CampusLocation, Array<{ node: CampusLocation; distance: number }>>;
  for (const loc of CAMPUS_LOCATIONS) {
    adj[loc] = [];
  }
  for (const { u, v, distance } of CAMPUS_EDGES) {
    adj[u].push({ node: v, distance });
    adj[v].push({ node: u, distance });
  }
  for (const loc of CAMPUS_LOCATIONS) {
    adj[loc].sort((a, b) => a.node.localeCompare(b.node));
  }
  return adj;
}
