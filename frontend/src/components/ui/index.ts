// 基础UI组件统一导出
export { Button, type ButtonProps, type ButtonVariant, type ButtonSize } from './Button';
export { Input, type InputProps, type InputType, type InputState, type InputSize } from './Input';
export { Card, CardHeader, CardBody, CardFooter, type CardProps, type CardVariant, type CardSize, type CardPadding } from './Card';
export { Alert, type AlertProps, type AlertVariant, type AlertSize } from './Alert';
export { Checkbox, type CheckboxProps, type CheckboxSize } from './Checkbox';
export { Select, type SelectProps, type SelectOption, type SelectSize } from './Select';

// 新增UI组件
export { Tabs, TabsList, TabsTrigger, TabsContent, type TabsProps, type TabsListProps, type TabsTriggerProps, type TabsContentProps, type TabsVariant, type TabsSize } from './Tabs';
export { Label, type LabelProps, type LabelSize, type LabelVariant } from './Label';
export { Switch, type SwitchProps, type SwitchSize, type SwitchVariant } from './Switch';
export { Badge, type BadgeProps, type BadgeVariant, type BadgeSize } from './Badge';
export { Table, TableHeader, TableBody, TableRow, TableHead, TableCell, type TableProps, type TableHeaderProps, type TableBodyProps, type TableRowProps, type TableHeadProps, type TableCellProps, type TableVariant, type TableSize } from './Table';
export { Dialog, DialogTrigger, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter, type DialogProps, type DialogContentProps, type DialogHeaderProps, type DialogTitleProps, type DialogDescriptionProps, type DialogFooterProps, type DialogTriggerProps, type DialogSize } from './Dialog';
export { Progress, type ProgressProps, type ProgressVariant, type ProgressSize } from './Progress';
export { Separator, type SeparatorProps, type SeparatorOrientation, type SeparatorVariant } from './Separator';

// 主题相关
export { ThemeProvider, useTheme, type ThemeContextType } from '../../contexts/ThemeContext';

// v4.0 科技感组件
export { ParticlesBackground } from './ParticlesBackground';
export { HolographicCard, type HolographicCardProps } from './HolographicCard';
export { TypewriterText } from './TypewriterText';
export { DataFlowLine } from './DataFlowLine';
export { CounterAnimation } from './CounterAnimation';
export { V4PageWrapper, type V4PageWrapperProps } from './V4PageWrapper';