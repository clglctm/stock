import React, { useEffect, useState } from 'react';
import './TypewriterText.css';

interface TypewriterTextProps {
  text: string | string[];
  speed?: number;
  delay?: number;
  cursor?: boolean;
  className?: string;
  onComplete?: () => void;
}

export const TypewriterText: React.FC<TypewriterTextProps> = ({
  text,
  speed = 50,
  delay = 0,
  cursor = true,
  className = '',
  onComplete,
}) => {
  const [displayText, setDisplayText] = useState('');
  const [isComplete, setIsComplete] = useState(false);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [textArrayIndex, setTextArrayIndex] = useState(0);

  const textArray = Array.isArray(text) ? text : [text];
  const currentText = textArray[textArrayIndex];

  useEffect(() => {
    const timer = setTimeout(() => {
      if (currentIndex < currentText.length) {
        setDisplayText((prev) => prev + currentText[currentIndex]);
        setCurrentIndex((prev) => prev + 1);
      } else if (textArrayIndex < textArray.length - 1) {
        // Move to next text in array after a pause
        const pauseTimer = setTimeout(() => {
          setTextArrayIndex((prev) => prev + 1);
          setCurrentIndex(0);
          setDisplayText('');
        }, 1000);
        return () => clearTimeout(pauseTimer);
      } else {
        setIsComplete(true);
        onComplete?.();
      }
    }, currentIndex === 0 ? delay : speed);

    return () => clearTimeout(timer);
  }, [currentIndex, textArrayIndex, currentText, textArray, speed, delay, onComplete]);

  return (
    <span className={`typewriter-text ${isComplete ? 'typewriter-complete' : ''} ${className}`}>
      {displayText}
      {cursor && !isComplete && <span className="typewriter-cursor">|</span>}
    </span>
  );
};
