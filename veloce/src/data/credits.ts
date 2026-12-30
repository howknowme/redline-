/** Bodies built on third-party models: the licence asks for author, source, licence and a note on changes. */
export interface Credit { car: string; title: string; author: string; url: string; /** share-alike source: our edited model keeps the same licence */ sa?: true }
export const LICENCE = 'https://creativecommons.org/licenses/by/4.0/', LICENCE_SA = 'https://creativecommons.org/licenses/by-sa/4.0/';
export const CREDITS: Credit[] = [
  { car: 'toyota-supra-mk4', title: '1993 toyota supra', author: 'ShaheerHashmi', url: 'https://sketchfab.com/3d-models/1993-toyota-supra-0c810d1e1fc74f14b9254bba09539f7b' },
  { car: 'ferrari-sf90-stradale', title: '2020 Ferrari SF90 Stradale', author: '_Sheep19', url: 'https://sketchfab.com/3d-models/2020-ferrari-sf90-stradale-b5bd45c9ebd54d25b990a38de04d72e2' },
  { car: 'mclaren-720s', title: '2017 Mclaren 720s', author: '_Sheep19', url: 'https://sketchfab.com/3d-models/2017-mclaren-720s-f7bece69400f4640a4a3be746b44998b' },
  { car: 'lamborghini-revuelto', title: 'Free Lamborghini Revuelto', author: 'ALIEEEN', url: 'https://sketchfab.com/3d-models/free-lamborghini-revuelto-cf52245eb68f48daa909c7ad2a8deaa3' },
  { car: 'nissan-gt-r-r35', title: 'Nissan GT-R R35 Nismo', author: 'vecarz', url: 'https://sketchfab.com/3d-models/nissan-gt-r-r35-nismo-wwwvecarzcom-9cfbe4727b7f4af0a11772687c4a1f59' },
  { car: 'bmw-m4-competition', title: 'BMW M4 G82 Coupe', author: 'SLB', url: 'https://sketchfab.com/3d-models/bmw-m4-g82-coupe-free-high-detail-8704e302e4214c849bc607edb294be8a' },
  { car: 'bugatti-chiron', title: 'Free Bugatti Chiron', author: 'ALIEEEN', url: 'https://sketchfab.com/3d-models/free-bugatti-chiron-374890e62c5a44e9a739ca638b6e0a18' },
  { car: 'audi-r8-v10', title: 'Audi R8 3D model', author: 'IPfuentes', url: 'https://sketchfab.com/3d-models/audi-r8-3d-model-d999506c52cf4313aad5220f4af2da6c' },
  { car: 'mercedes-amg-gt', title: 'Mercedes-Benz AMG GT-R (2017)', author: 'SimonStrikesBack', url: 'https://sketchfab.com/3d-models/mercedes-benz-amg-gt-r-2017-2c21b97ff3dc4fc3b1ef9e4bb0164318' },
  { car: 'porsche-911-gt3-rs', title: '(FREE) Porsche 911 Carrera 4S', author: 'Karol Miklas', url: 'https://sketchfab.com/3d-models/free-porsche-911-carrera-4s-d01b254483794de3819786d93e0e1ebf', sa: true },
];
