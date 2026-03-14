import React, { useRef, useState } from 'react';
import './HolographicCard.css';

export interface HolographicCardProps {
  children: React.ReactNode;
  icon?: React.ReactNode;
  title?: string;
  description?: string;
  features?: string[];
  glowColor?: 'blue' | 'purple' | 'cyan' | 'orange';
  variant?: 'default' | 'featured';
  className?: string;
  onClick?: () => void;
}

export const HolographicCard: React.FC<HolographicCardProps> = ({
  children,
  icon,
  title,
  description,
  features,
  glowColor = 'blue',
  variant = 'default',
  className = '',
  onClick,
}) => {
  const cardRef = useRef<HTMLDivElement>(null);
  const [isHovered, setIsHovered] = useState(false);

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!cardRef.current) return;

    const rect = cardRef.current.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    const centerX = rect.width / 2;
    const centerY = rect.height / 2;

    const rotateX = (y - centerY) / 10;
    const rotateY = (centerX - x) / 10;

    cardRef.current.style.setProperty('--rotate-x', `${rotateX}deg`);
    cardRef.current.style.setProperty('--rotate-y', `${rotateY}deg`);
  };

  const handleMouseLeave = () => {
    if (!cardRef.current) return;
    cardRef.current.style.setProperty('--rotate-x', '0deg');
    cardRef.current.style.setProperty('--rotate-y', '0deg');
    setIsHovered(false);
  };

  const colorClass = {
    blue: 'holographic-glow-blue',
    purple: 'holographic-glow-purple',
    cyan: 'holographic-glow-cyan',
    orange: 'holographic-glow-orange',
  }[glowColor];

  const variantClass = variant === 'featured' ? 'holographic-card-featured' : '';

  return (
    <div
      ref={cardRef}
      className={`holographic-card ${colorClass} ${variantClass} ${isHovered ? 'holographic-card-hovered' : ''} ${className}`}
      onMouseMove={handleMouseMove}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={handleMouseLeave}
      onClick={onClick}
    >
      <div className="holographic-card-inner">
        <div className="holographic-card-border">
          <span className="holographic-card-border-dot holographic-card-border-dot-1"></span>
          <span className="holographic-card-border-dot holographic-card-border-dot-2"></span>
          <span className="holographic-card-border-dot holographic-card-border-dot-3"></span>
          <span className="holographic-card-border-dot holographic-card-border-dot-4"></span>
        </div>

        {(icon || title || description) && (
          <div className="holographic-card-header">
            {icon && <div className="holographic-card-icon">{icon}</div>}
            <div className="holographic-card-title-section">
              {title && <h3 className="holographic-card-title">{title}</h3>}
              {description && <p className="holographic-card-description">{description}</p>}
            </div>
          </div>
        )}

        {features && features.length > 0 && (
          <ul className="holographic-card-features">
            {features.map((feature, index) => (
              <li key={index} className="holographic-card-feature">
                <span className="holographic-card-feature-bullet"></span>
                {feature}
              </li>
            ))}
          </ul>
        )}

        <div className="holographic-card-content">{children}</div>

        <div className="holographic-card-scanline"></div>
        <div className="holographic-card-shine"></div>
      </div>
    </div>
  );
};
