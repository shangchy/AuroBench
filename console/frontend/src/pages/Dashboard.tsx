import { Card, Col, Row, Statistic } from 'antd'
import {
  ApiOutlined,
  FileSearchOutlined,
  PlayCircleOutlined,
  TeamOutlined,
} from '@ant-design/icons'

export default function Dashboard() {
  return (
    <div>
      <Row gutter={16}>
        <Col span={6}>
          <Card>
            <Statistic title="模型数量" value={8} prefix={<ApiOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="评测任务" value={0} prefix={<PlayCircleOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="用户数量" value={1} prefix={<TeamOutlined />} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="今日调用量" value={0} prefix={<FileSearchOutlined />} />
          </Card>
        </Col>
      </Row>
    </div>
  )
}
